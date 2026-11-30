---
title: Pandas, Polars, DuckDB, PyArrow 재현 가능 벤치마크
subtitle: 동일 Parquet 데이터셋 기반 성능, 메모리, 결과 동등성 실증 비교
kernelspec:
  name: python3
  display_name: Python 3
---

(benchmark-dataframe-engines)=
# Pandas, Polars, DuckDB, PyArrow 재현 가능 벤치마크

본 문서는 주피터 북 2(Jupyter Book 2)를 활용하여 재현 가능한 웹 문서를 작성하는 실제 사례를 제시합니다. 형식적인 연습 과제 대신, 데이터 공학 실무에서 가장 널리 쓰이는 파이썬(Python) 데이터 처리 엔진 4종인 판다스(Pandas), 폴라스(Polars), 덕디비(DuckDB), 파이애로우(PyArrow)를 동일한 조건에서 실측하고 검증한 결과를 기록합니다.

본 벤치마크는 공개 벤치마크 저장소인 [python-performance-benchmarks](https://github.com/DmitriySimb/python-performance-benchmarks/blob/main/README.md)의 설계 철학을 바탕으로 구성하였습니다. GitHub 저장소 단일 파일 용량 제한(100 MiB)을 고려하여 저장소 `data/benchmark/` 경로에 직접 포함된 1만, 10만, 100만 행 파케이(Parquet) 데이터셋(총 약 20 MiB)을 기본 기준으로 삼아 필터링, 그룹 집계, 조인, 문자열 정규화, 시간대별 집계, 윈도우 연산 및 정렬을 수행하고 결과 행 수와 해시(hash) 일치 여부까지 자동으로 검증합니다.

## 1. 실험 환경 및 변수 통제

벤치마크 결과의 신뢰성을 확보하기 위해 모든 실행은 단일 머신에서 동일한 변수 통제 규칙 아래 수행하였습니다.

### 1.1 하드웨어 및 소프트웨어 환경

1. 운영체제와 아키텍처는 Windows 11(AMD64) 환경이며, 물리 코어 8개(논리 코어 16개)와 총 23.31 GiB 메모리를 탑재한 시스템에서 측정하였습니다.
2. 파이썬 런타임은 `uv`로 관리되는 CPython 3.15.1을 사용하였습니다.
3. 모든 엔진은 단일 가상환경(`.venv`)에 고정된 버전으로 설치하였습니다.

| 항목 | 측정 환경 사양 |
| --- | --- |
| 측정 시각(UTC) | 2026-11-30T02:24:45Z |
| 운영체제 | Windows 11 (AMD64) |
| CPU / 메모리 | 8 물리 코어(16 논리 코어) / 23.31 GiB RAM |
| Python 버전 | 3.15.1 |
| 통제 스레드(thread) 수 | 4 |
| Pandas / Polars | 3.1.1 / 2.2.0 |
| DuckDB / PyArrow | 2.0.1 / 26.0.1 |
| NumPy | 2.5.5 |

### 1.2 변수 통제 원칙

- 동일 데이터 파일: 고정 난수 시드(`seed=42`)로 생성하여 `data/benchmark/`에 포함된 Snappy 압축 Parquet 파일을 모든 엔진이 그대로 입력으로 읽음
- 동일 논리 쿼리: 각 엔진의 관용적 API(Pandas DataFrame, Polars LazyFrame, DuckDB SQL, PyArrow Table/Compute)로 완전히 동일한 수학적 연산을 구현함
- 동일 스레드 수 제한: `POLARS_MAX_THREADS=4`, `OMP_NUM_THREADS=4`, DuckDB `SET threads = 4`, PyArrow `set_cpu_count(4)` 및 `set_io_thread_count(4)`로 병렬 스레드 수를 4로 통제함
- 모듈 임포트 시간 분리: `import pandas` 등 일회성 모듈 로딩 시간은 제외하고 순수 쿼리 실행 구간의 벽시계 시간(wall-clock time)만 `time.perf_counter()`로 측정함
- 독립 서브프로세스 격리 측정: 한 프로세스에서 여러 엔진을 연속 실행하면 메모리 할당자 캐시로 인해 피크 메모리(peak RSS memory)가 오염되므로, 모든 엔진과 작업 조합을 독립된 자식 프로세스(subprocess)에서 실행하여 OS 수준의 피크 워킹 셋(`peak_wset`)을 측정함
- 반복 측정 중앙값 사용: 모든 규모(1만, 10만, 100만 행)를 3회 반복 측정한 뒤 중앙값(median)을 대표값으로 채택함

### 1.3 벤치마크 데이터셋 구성

주문 사실 테이블(`orders_{n}.parquet`)은 9개 컬럼(`order_id`, `customer_id`, `category`, `region`, `status`, `raw_code`, `quantity`, `amount`, `order_ts`)으로 구성되며, 고객 차원 테이블(`customers.parquet`)은 5만 행과 3개 컬럼(`customer_id`, `tier`, `discount_rate`)으로 구성됩니다. 아래 4개 파일은 모두 저장소의 `data/benchmark/` 경로에 포함되어 있어 별도 생성 없이 바로 재현할 수 있습니다.

| 데이터셋 | 행 수 | Parquet 파일 크기(MiB) |
| --- | ---: | ---: |
| customers.parquet | 50,000 | 0.38 |
| orders_10000.parquet | 10,000 | 0.27 |
| orders_100000.parquet | 100,000 | 2.36 |
| orders_1000000.parquet | 1,000,000 | 17.05 |

## 2. 벤치마크 작업 정의와 결과 동등성 검증

### 2.1 6가지 핵심 작업

1. 조건 필터 및 정렬(`filter`): 주문 상태가 `completed`이고 금액이 250.0 이상이며 수량이 10 이상인 행을 추출한 뒤, 금액 내림차순과 주문 번호 오름차순으로 정렬합니다.
2. 그룹 집계(`groupby`): `category`와 `region` 기준으로 묶어 주문 건수, 총액, 평균 금액을 산출하고 오름차순 정렬합니다.
3. 두 테이블 조인 및 집계(`join`): 주문 테이블과 고객 테이블을 `customer_id`로 내부 조인(inner join)하여 할인 적용 순매출을 계산한 뒤, 고객 등급(`tier`)과 지역(`region`)별로 집계합니다.
4. 문자열 정규화(`string_norm`): `raw_code` 컬럼의 앞뒤 공백을 제거하고 소문자로 변환한 뒤 밑줄(`_`)을 하이픈(`-`)으로 치환하여 정제된 코드별 건수와 총액을 집계합니다.
5. 시간대별 집계(`time_agg`): `order_ts` 타임스탬프에서 시(hour, 0~23)를 추출하여 시간대별 주문 건수와 매출 합계를 집계합니다.
6. 윈도우 연산 및 상위 정렬(`window_sort`): 완료된 주문에 대해 카테고리별 평균 금액(`AVG(amount) OVER (PARTITION BY category)`)과의 편차를 계산하고, 편차 내림차순으로 상위 500건을 추출합니다.

### 2.2 결과 행 수 및 SHA-256 해시 검증

성능 비교에 앞서 네 엔진이 실제로 동일한 결과를 계산했는지 확인하는 과정은 재현 가능 벤치마크의 필수 조건입니다. 본 실험에서는 각 엔진의 출력 결과를 표준 애로우(Arrow) 테이블로 변환한 뒤 부동소수점 컬럼을 소수점 둘째 자리까지 반올림하고 바이트 스트림의 SHA-256 해시 앞 16자리를 계산하여 전수 비교하였습니다.

:::{note} 결과 동등성 검증 요약
3개 데이터 규모(1만, 10만, 100만 행)와 6개 작업으로 구성된 총 18개 실험 조합(엔진별 총 72개 측정 케이스) 모두에서 Pandas, Polars, DuckDB, PyArrow의 결과 행 수와 SHA-256 해시가 100% 일치하였습니다.
:::

아래 표는 저장소 포함 최대 규모인 100만 행 데이터셋에서의 검증 결과입니다.

| 작업 | 출력 행 수 | 검증 SHA-256 해시(앞 16자리) | 4개 엔진 일치 여부 |
| --- | ---: | --- | --- |
| filter | 194,461 | `16399effcb2f27b8` | 일치 |
| groupby | 36 | `e238b42f093f0a4b` | 일치 |
| join | 24 | `c32d862787c0e052` | 일치 |
| string_norm | 8 | `09896a7234140c95` | 일치 |
| time_agg | 24 | `9faa15967741b2ba` | 일치 |
| window_sort | 500 | `9ea2d45e48baa28e` | 일치 |

## 3. 벤치마크 결과 분석

### 3.1 벽시계 시간 확장성(1만~100만 행)

데이터 규모가 1만 행에서 100만 행으로 100배 커질 때 각 엔진의 벽시계 시간이 어떻게 변하는지 로그-로그(log-log) 스케일로 확인하였습니다.

```{figure} ./figures/benchmark_wall_time.png
:name: fig-wall-time
:width: 100%
:align: center

1만 행에서 100만 행까지의 6개 작업별 벽시계 시간 확장성 비교(4스레드 통제, 로그-로그 스케일).
```

소규모 데이터(1만 행)와 100만 행에서의 실측 벽시계 시간은 아래 두 표와 같습니다.

1만 행 기준 벽시계 시간(단위: 초)은 다음과 같습니다.

| 작업 | Pandas(s) | Polars(s) | DuckDB(s) | PyArrow(s) |
| --- | ---: | ---: | ---: | ---: |
| filter | 0.0346 | 0.0064 | 0.0414 | 0.0052 |
| groupby | 0.0384 | 0.0066 | 0.0421 | 0.0046 |
| join | 0.0625 | 0.0082 | 0.0455 | 0.0120 |
| string_norm | 0.0391 | 0.0066 | 0.0434 | 0.0077 |
| time_agg | 0.0419 | 0.0068 | 0.0412 | 0.0043 |
| window_sort | 0.0393 | 0.0074 | 0.0456 | 0.0064 |

100만 행 기준 벽시계 시간(단위: 초)은 다음과 같습니다.

| 작업 | Pandas(s) | Polars(s) | DuckDB(s) | PyArrow(s) |
| --- | ---: | ---: | ---: | ---: |
| filter | 0.1413 | 0.0319 | 0.1153 | 0.0840 |
| groupby | 0.1533 | 0.0199 | 0.0589 | 0.0416 |
| join | 0.2129 | 0.0325 | 0.0898 | 0.0692 |
| string_norm | 0.2324 | 0.0186 | 0.0680 | 0.1778 |
| time_agg | 0.0756 | 0.0252 | 0.0703 | 0.0233 |
| window_sort | 0.2433 | 0.0242 | 0.0914 | 0.2345 |

```{figure} ./figures/benchmark_speedup.png
:name: fig-speedup
:width: 95%
:align: center

100만 행 데이터셋에서 Pandas(1.0x) 대비 Polars, DuckDB, PyArrow의 상대적 속도 향상 배수.
```

[](#fig-wall-time)과 [](#fig-speedup)에서 확인할 수 있는 핵심 경향은 다음과 같습니다.

1. 1만 행 소규모 구간에서는 PyArrow(4.3~12.0 ms)와 Polars(6.4~8.2 ms)가 가장 빠르게 응답하였습니다. 반면 DuckDB는 인메모리 연결 초기화와 SQL 플래너 기동에 약 40 ms의 고정 오버헤드가 발생하여 1만 행 단건 호출에서는 Pandas(34.6~62.5 ms)와 비슷하거나 일부 작업에서 소폭 느린 모습을 보였습니다.
2. 100만 행 구간에서는 Polars가 6개 작업 중 5개에서 가장 빠른 벽시계 시간을 기록하였습니다. 특히 문자열 정규화(`string_norm`)에서 Pandas 대비 12.5배, 윈도우 연산 및 정렬(`window_sort`)에서 10.1배, 그룹 집계(`groupby`)에서 7.7배, 두 테이블 조인(`join`)에서 6.5배 빨랐습니다.
3. 시간대별 집계(`time_agg`)에서는 PyArrow(0.0233초, Pandas 대비 3.2배)가 Polars(0.0252초, 3.0배)를 근소하게 앞섰으며, 그룹 집계(0.0416초)와 조인(0.0692초)에서도 Pandas 대비 3배 이상 빠른 성능을 보였습니다.
4. DuckDB는 100만 행 구간부터 초기 오버헤드가 상쇄되며 `string_norm`(3.4배), `window_sort`(2.7배), `groupby`(2.6배), `join`(2.4배)에서 Pandas를 크게 앞섰습니다. 반면 `pyarrow.compute` 계층은 기본 SQL 윈도우 연산자가 없어 셀프 조인과 전체 정렬을 수행한 `window_sort`(0.2345초)에서 Pandas(0.2433초)와 비슷한 수준에 머물렀습니다.

### 3.2 피크 RSS 메모리 사용량(100만 행)

실무에서 데이터 파이프라인의 안정성을 좌우하는 핵심 지표는 실행 시간보다 피크 메모리 사용량인 경우가 많습니다.

```{figure} ./figures/benchmark_peak_rss.png
:name: fig-peak-rss
:width: 100%
:align: center

100만 행 데이터셋에서 독립 서브프로세스로 측정한 엔진별 피크 RSS 메모리(MiB).
```

100만 행 기준 피크 RSS 메모리(단위: MiB)는 다음과 같습니다.

| 작업 | Pandas(MiB) | Polars(MiB) | DuckDB(MiB) | PyArrow(MiB) |
| --- | ---: | ---: | ---: | ---: |
| filter | 232.95 | 128.32 | 106.21 | 194.93 |
| groupby | 218.41 | 136.70 | 86.49 | 166.77 |
| join | 263.65 | 164.73 | 95.20 | 241.82 |
| string_norm | 215.98 | 118.87 | 86.26 | 195.27 |
| time_agg | 175.70 | 128.08 | 94.11 | 146.88 |
| window_sort | 266.97 | 138.70 | 93.64 | 262.06 |

[](#fig-peak-rss)가 보여주는 메모리 구조의 차이는 100만 행에서도 뚜렷합니다.

1. DuckDB는 6개 작업 전 영역에서 가장 낮은 메모리를 사용하였습니다. `groupby` 86.5 MiB, `string_norm` 86.3 MiB, `window_sort` 93.6 MiB, `join` 95.2 MiB로 Pandas(216~267 MiB) 대비 약 35~45% 수준의 메모리만으로 동일한 연산을 완료하였습니다. 이는 Parquet 행 그룹을 벡터 청크 단위로 스트리밍 처리하며 전체 테이블 구체화(materialization)를 피하기 때문입니다.
2. Polars는 지연 실행(lazy evaluation) 기반의 프로젝션 및 조건 푸시다운(projection and predicate pushdown) 덕분에 119~165 MiB 수준으로 메모리를 안정적으로 유지하였습니다.
3. Pandas는 100만 행을 메모리에 적재하고 중간 객체를 생성하는 과정에서 176~267 MiB를 점유하였습니다. 이 선형 증가 추세를 1,000만~1억 행 이상으로 외삽하면 Pandas는 수 GiB에서 수십 GiB의 메모리를 요구하며 일반 노트북 환경에서 메모리 부족(OOM)으로 중단될 위험이 높습니다.
4. PyArrow는 `time_agg`(146.9 MiB)와 `groupby`(166.8 MiB)에서는 효율적이었으나, 조인 결과 테이블을 메모리에 구체화하는 `join`(241.8 MiB)과 `window_sort`(262.1 MiB)에서는 Pandas와 유사한 수준의 메모리를 사용하였습니다.

### 3.3 데이터 규모별 트레이드오프와 엔진 선택 기준

- 소규모 데이터(1만~10만 행) 또는 짧은 반복 호출: 연결 초기화 오버헤드가 있는 DuckDB 단건 호출보다 Polars나 PyArrow가 유리하며, 기존 과학 계산 생태계(scikit-learn, statsmodels 등)와 긴밀히 연동해야 한다면 Pandas의 편의성이 여전히 유효함
- 중·대규모 인메모리 분석(100만~수천만 행): 표현력 높은 데이터프레임 API와 최고 수준의 멀티스레드 실행 속도가 필요하다면 Polars가 가장 균형 잡힌 선택지임
- 초대용량 단일 머신 분석(1,000만~1억 행 이상) 및 SQL 기반 워크플로: 메모리 상한이 엄격하거나 디스크 기반 스필링(out-of-core spilling)이 필요한 환경에서는 DuckDB의 낮은 피크 RSS와 표준 SQL 인터페이스가 결정적인 강점을 발휘함
- 엔진 간 제로 카피(zero-copy) 데이터 교환 및 저수준 파일 입출력: PyArrow는 독립적인 고급 분석 엔진이라기보다 Parquet 입출력과 엔진 간 메모리 공유 계층으로 결합할 때 가장 큰 가치를 발휘함

## 4. 로컬 환경에서 벤치마크 재현하기

본 저장소의 `data/benchmark/` 경로에 1만~100만 행 Parquet 파일이 이미 포함되어 있으므로, 저장소를 복제한 직후 바로 벤치마크와 시각화를 재현할 수 있습니다.

### 4.1 환경 구성 및 전체 실행

1. `uv`를 사용하여 프로젝트 의존성을 설치합니다.
2. 벤치마크 실행 모듈을 호출하면 `data/benchmark/`의 Parquet 데이터셋을 읽어 `content/data/benchmark_results.json` 및 `content/data/benchmark_results.csv`에 결과를 저장합니다.
3. 시각화 모듈을 실행하여 `content/figures/` 경로의 그래프 3종을 갱신합니다.

::::{tab-set}
:::{tab-item} Windows (PowerShell)
```powershell
uv sync
.venv\Scripts\Activate.ps1
python -m workshop_template.benchmark.runner --sizes 10000 100000 1000000 --threads 4 --repeats 3
python -m workshop_template.benchmark.plot
```
:::
:::{tab-item} Linux / macOS
```bash
uv sync
source .venv/bin/activate
python -m workshop_template.benchmark.runner --sizes 10000 100000 1000000 --threads 4 --repeats 3
python -m workshop_template.benchmark.plot
```
:::
::::

:::{tip} 1,000만~1억 행 대용량 확장 실험
GitHub 용량 제한 때문에 기본 저장소에서는 100만 행까지만 포함하였지만, 로컬 머신에서 `--sizes 10000 100000 1000000 10000000` 또는 `--sizes 100000000` 옵션을 전달하면 대용량 Parquet 파일을 자동 생성하여 실행할 수 있습니다. 생성된 1,000만 행 이상 파일은 `.gitignore`에 의해 Git 커밋에서 자동 제외됩니다.
:::

:::{warning} 측정 재현 시 유의사항
백그라운드 프로세스 부하, 노트북 전원 모드(배터리/성능), OS 파일 시스템 페이지 캐시 상태에 따라 절대 벽시계 시간은 머신마다 달라질 수 있습니다. 따라서 다른 환경에서 재현할 때는 절대 시간보다 엔진 간 상대 배수와 피크 RSS 추이, 그리고 해시 검증 일치 여부를 함께 비교하시기 바랍니다.
:::

## 5. 참고 자료

1. 벤치마크 설계 참고 저장소: [DmitriySimb/python-performance-benchmarks](https://github.com/DmitriySimb/python-performance-benchmarks/blob/main/README.md)
2. 프로젝트 내 벤치마크 소스 코드: `src/workshop_template/benchmark/data_gen.py`, `src/workshop_template/benchmark/engines.py`, `src/workshop_template/benchmark/worker.py`, `src/workshop_template/benchmark/runner.py`, `src/workshop_template/benchmark/plot.py`
3. 저장소 포함 Parquet 데이터셋: `data/benchmark/customers.parquet`, `data/benchmark/orders_10000.parquet`, `data/benchmark/orders_100000.parquet`, `data/benchmark/orders_1000000.parquet`
4. 실측 원본 데이터: `content/data/benchmark_results.json`, `content/data/benchmark_results.csv`
