---
title: Hands-On 소개
subtitle: Jupyter Book 2와 MyST로 구축하는 재현 가능한 웹 문서
---

(workshop-intro)=
# Hands-On 소개

본 Hands-On은 주피터 북 2(Jupyter Book 2)와 마리스트(MyST Markdown), 그리고 파이썬(Python) 패키지 관리자 `uv`를 활용하여 재현 가능한 기술·학술 웹 문서를 작성하고 배포하는 전 과정을 다룹니다. 코드와 설명 문서가 분리되어 발생하는 수치 불일치 문제를 해결하고, 누구나 동일한 결과를 검증할 수 있는 신뢰성 높은 문서를 만드는 데 초점을 맞춥니다.

## 1. 왜 재현 가능한 웹 문서인가요?

기존의 보고서나 강의 자료 작성 과정에서는 분석 스크립트, 그래프 이미지, 본문 텍스트가 서로 다른 도구에 흩어져 관리되는 경우가 많습니다. 데이터가 갱신되거나 실험 조건이 바뀌면 문서 속 표와 그림을 수동으로 다시 붙여 넣어야 하며, 이 과정에서 출처와 실행 환경이 누락되기 쉽습니다.

주피터 북 2는 다음과 같은 구조로 이러한 문제를 해결합니다.

1. 단일 소스 멀티 포맷(single-source multi-format): 하나의 마크다운(`.md`) 또는 노트북(`.ipynb`) 원고에서 인터랙티브 웹 문서(HTML)와 타입스트(Typst) 기반 고품질 PDF를 동시에 생성합니다.
2. 코드와 서술의 통합: 데이터 생성, 분석, 검증, 시각화 코드와 해석 문서를 같은 저장소에서 관리하여 버전 이력과 실행 결과를 함께 추적합니다.
3. 구조화된 교차 참조(cross-reference): 그림, 표, 수식, 섹션, 참고문헌을 명시적 라벨로 연결하여 번호가 자동으로 관리되며, 웹 화면에서 마우스 오버 미리보기를 제공합니다.
4. 자동화된 검증과 배포: `uv`의 잠금 파일(`uv.lock`)로 실행 환경을 고정하고, 깃허브 액션(GitHub Actions)을 통해 문서 빌드와 깃허브 페이지(GitHub Pages) 배포를 자동화합니다.

## 2. 이 Hands-On의 구성

본 문서는 개념 이해부터 실전 벤치마크 보고서 작성까지 네 단계로 이어집니다.

1. 소개([workshop-intro](#workshop-intro)): 주피터 북 2와 MyST의 핵심 아키텍처, `uv` 통합 환경 구성을 살펴봅니다.
2. MyST 문법 치트 시트([myst-cheat-sheet](#myst-cheat-sheet)): 재현 가능한 기술 문서 작성에 자주 사용하는 지시어, 수식, 그림, 표, 코드 셀 문법을 한눈에 정리합니다.
3. 단계별 제작 레슨([hands-on-tutorial](#hands-on-tutorial)): 알고리즘과 시간 복잡도를 주제로 프로젝트 초기화부터 실행 가능 노트북, PDF 내보내기, GitHub Pages 배포까지 직접 실습합니다.
4. 실증 벤치마크 보고서([benchmark-dataframe-engines](#benchmark-dataframe-engines)): 형식적인 연습 과제 대신 판다스(Pandas), 폴라스(Polars), 덕디비(DuckDB), 파이애로우(PyArrow) 4개 엔진을 1만~100만 행 파케이(Parquet) 데이터셋에서 실측하고 SHA-256 해시로 결과 동등성을 검증한 실제 문서를 확인합니다.

## 3. 단일 도구(`uv`) 기반 통합 환경

본 저장소는 별도의 콘다(conda)나 `pixi` 없이 `uv` 하나로 파이썬 벤치마크 패키지와 주피터 북 2 문서 빌드 도구를 모두 관리합니다.

- 환경 동기화: `uv sync`
- 주피터 랩(JupyterLab) 편집기 실행: `uv run jupyter lab`
- 웹 문서 실시간 미리보기: `uv run myst start`
- 정적 HTML 웹사이트 빌드: `uv run myst build --html`
- Typst 기반 PDF 빌드: `uv run myst build --pdf`

:::{tip} 공식 문서 안내
본 Hands-On은 실습 중심의 안내서이며, 모든 세부 옵션과 고급 확장 기능은 [Jupyter Book 2 공식 문서](https://next.jupyterbook.org/)와 [MyST 공식 가이드](https://mystmd.org/guide)를 함께 참고하시기 바랍니다.
:::
