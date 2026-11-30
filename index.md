---
title: Jupyter Book 2 재현 가능 벤치마크 Hands-On
site:
  hide_outline: true
  hide_toc: true
  hide_title_block: true
---

<div style="text-align: center;">

# Jupyter Book 2 재현 가능 벤치마크 Hands-On

</div>


<div style="text-align: center; font-size: 1.1em; margin-bottom: 1.5rem;">
동일한 Parquet 데이터셋 기반 Pandas, Polars, DuckDB, PyArrow 실증 벤치마크와 재현 가능한 웹 문서 작성 Hands-On
</div>

<div style="text-align: center; margin-bottom: 2rem;">
Sangkon Han
</div>

## Hands-On 안내

본 웹 문서는 주피터 북 2(Jupyter Book 2)와 마리스트(MyST Markdown), 그리고 파이썬(Python) 패키지 관리자 `uv`를 결합하여 재현 가능한 기술 문서를 작성하는 과정을 다룹니다. 형식적인 연습 문제 대신 판다스(Pandas), 폴라스(Polars), 덕디비(DuckDB), 파이애로우(PyArrow) 4개 엔진을 1만~100만 행 규모의 동일한 파케이(Parquet) 데이터셋에서 실측하고 검증한 벤치마크 페이지를 중심으로 구성하였습니다.

::::{grid} 1 1 2 2

:::{card} 실증 벤치마크 보고서
:link: content/benchmark_dataframe_engines.md

1만~100만 행 Parquet 데이터셋에서 4개 엔진의 벽시계 시간, 피크 RSS 메모리, SHA-256 해시 동등성을 실측하고 분석한 핵심 페이지입니다.
:::

:::{card} 소개
:link: content/intro.md

주피터 북 2와 MyST의 기본 구조, 온라인 웹 문서 및 Typst 기반 PDF 자동 배포 흐름을 살펴봅니다.
:::

:::{card} MyST 문법 치트 시트
:link: content/cheat-sheet.md

그림, 표, 수식, 상호 참조, 코드 셀 등 재현 가능한 문서 작성에 자주 쓰이는 MyST 마크다운 문법을 정리합니다.
:::

:::{card} 단계별 제작 레슨
:link: content/hands-on.md

저장소 설정부터 첫 페이지 편집, 실행 가능 코드 블록, GitHub Actions 배포까지 차례대로 실습합니다.
:::

:::{card} Jupyter Notebook 실행 예제
:link: content/benchmark_notebook.ipynb

`src` 벤치마크 코드를 `.ipynb` 노트북으로 구성하여 실시간 해시 검증, 결과 표, 동적 시각화를 직접 재현합니다.
:::

:::{card} Jupyter 아키텍처와 커스텀 커널
:link: content/jupyter-arch.md

프론트엔드·서버·커널 구조, ZeroMQ 메시징 프로토콜, 다언어 커널 및 커스텀 커널 패키징 방법을 정리합니다.
:::

::::

## 핵심 벤치마크 한눈에 보기

1. 결과 동등성 검증: 3개 데이터 규모(1만, 10만, 100만 행)와 6개 작업의 총 18개 조합(72개 케이스) 모두에서 4개 엔진의 결과 행 수와 SHA-256 해시가 100% 일치하였습니다.
2. 실행 속도 비교: 100만 행(4스레드 통제) 기준으로 Polars가 문자열 정규화 12.5배, 윈도우 연산 및 정렬 10.1배, 그룹 집계 7.7배, 조인 6.5배로 Pandas 대비 가장 높은 속도 향상을 보였습니다.
3. 메모리 효율성: DuckDB는 100만 행 전체 작업에서 86~106 MiB의 피크 메모리(peak RSS memory)만 점유하여 Pandas(176~267 MiB) 대비 가장 적은 메모리로 연산을 완료하였습니다.

:::{tip} 로컬 환경에서 바로 재현하기
터미널에서 `uv sync`를 실행한 뒤 `uv run myst start`로 본 문서를 미리 볼 수 있으며, `uv run python -m workshop_template.benchmark.runner`로 전체 벤치마크를 직접 재현할 수 있습니다.
:::
