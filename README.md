# Jupyter Book 2 재현 가능 벤치마크 Hands-On

> 본 저장소는 주피터 북 2(Jupyter Book 2)와 마리스트(MyST Markdown)를 활용하여 재현 가능한 웹 문서를 작성하고 배포하는 예제입니다. 판다스(Pandas), 폴라스(Polars), 덕디비(DuckDB), 파이애로우(PyArrow) 4개 파이썬(Python) 데이터 처리 엔진의 성능, 메모리, 결과 동등성을 실증적으로 비교하는 벤치마크 문서를 포함하고 있습니다.

## 프로젝트 구조

```text
/
├── content/
│   ├── intro.md                        # Hands-On 소개
│   ├── cheat-sheet.md                  # MyST Markdown 핵심 문법 치트 시트
│   ├── hands-on.md                     # 단계별 제작 레슨
│   ├── benchmark_dataframe_engines.md  # 실증 벤치마크 본문(MyST Markdown)
│   ├── benchmark_notebook.ipynb        # 실행 결과가 포함된 Jupyter Notebook 예제
│   ├── data/
│   │   ├── benchmark_results.json      # 환경 메타데이터, 해시 검증 및 실측 결과
│   │   └── benchmark_results.csv       # 표 형식 실측 결과
│   └── figures/
│       ├── benchmark_wall_time.png     # 1만~100만 행 벽시계 시간 확장성 그래프
│       ├── benchmark_peak_rss.png      # 100만 행 피크 RSS 메모리 비교 그래프
│       └── benchmark_speedup.png       # 100만 행 Pandas 대비 속도 향상 배수
├── data/
│   └── benchmark/                      # GitHub 업로드용 Parquet 데이터셋(1만~100만 행)
├── src/
│   └── workshop_template/
│       └── benchmark/
│           ├── data_gen.py             # 결정적 합성 Parquet 데이터셋 생성기
│           ├── engines.py              # 4개 엔진 × 6개 작업 구현 및 해시 검증
│           ├── worker.py               # 독립 서브프로세스 단일 실행 워커
│           ├── runner.py               # 전체 벤치마크 오케스트레이터
│           └── plot.py                 # matplotlib 기반 그래프 생성기
├── myst.yml                            # Jupyter Book 2 목차 및 사이트 설정
├── pyproject.toml                      # uv 기반 파이썬·문서 통합 의존성 관리
└── uv.lock                             # 재현 가능한 패키지 잠금 파일
```

## 빠른 시작

### 파이썬 환경 구성

1. 패키지 관리자 `uv`를 사용하여 가상환경과 의존성을 설치합니다.
2. 운영체제에 맞는 명령으로 가상환경을 활성화합니다.

```bash
uv sync
```

### 벤치마크 재현 및 그래프 생성

1. 저장소에 포함된 기본 데이터셋(1만~100만 행)을 대상으로 4스레드 통제 벤치마크를 실행합니다.
2. 실행이 완료되면 `content/data/`에 JSON 및 CSV 결과가 저장되며, 이어서 시각화 스크립트를 실행하여 `content/figures/`의 그래프를 갱신합니다.

```bash
uv run -m workshop_template.benchmark.runner --sizes 10000 100000 1000000 --threads 4 --repeats 3
uv run -m workshop_template.benchmark.plot
```

### 문서

`uv` 통합 환경에서 별도 도구 없이 주피터 랩(JupyterLab) 편집, 로컬 웹 미리보기, HTML 및 PDF 빌드를 모두 실행할 수 있습니다.

```bash
uv run jupyter lab
uv run jupyter book
uv run jupyter book 
jupyter book init --gh-pages
```

### 4. 코드 포맷팅

파이썬 소스 코드는 `black`을 사용하여 일관된 스타일로 관리합니다.

```bash
black src/
```

## 참고 자료 및 라이선스

- 벤치마크 설계 참고: [DmitriySimb/python-performance-benchmarks](https://github.com/DmitriySimb/python-performance-benchmarks/blob/main/README.md)
- 문서 및 템플릿 기반: [Jupyter Book 2 Workshop Template](https://github.com/jupyter-book/workshop-template)
- 라이선스: 본 저장소의 콘텐츠는 `CC-BY-4.0`, 코드는 `LICENSE` 파일의 규정을 따릅니다.
