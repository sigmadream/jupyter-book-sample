---
title: MyST 문법 치트 시트
subtitle: 재현 가능한 기술 문서를 위한 핵심 MyST Markdown 문법 요약
---

(myst-cheat-sheet)=
# MyST 문법 치트 시트

본 페이지는 주피터 북 2(Jupyter Book 2)에서 사용하는 마리스트(MyST Markdown)의 핵심 문법을 실무 중심으로 정리한 참고서입니다. 표준 마크다운 문법을 그대로 지원하면서 학술·기술 문서에 필요한 지시어(directive), 역할(role), 교차 참조(cross-reference), 실행 가능 코드 셀을 확장 제공합니다.

## 1. 프런트매터(frontmatter)와 페이지 라벨

문서 최상단에 YAML 블록으로 제목, 부제목, 실행 커널 정보를 선언할 수 있습니다. 섹션이나 페이지 바로 위에 `(라벨명)=` 형식을 적으면 다른 문서에서 링크로 참조할 수 있습니다.

````markdown
---
title: 문서 제목
subtitle: 문서 부제목
kernelspec:
  name: python3
  display_name: Python 3
---

(my-page-label)=
# 문서 제목
````

- 라벨 참조 문법: `[](#my-page-label)` 또는 `[원하는 링크 텍스트](#my-page-label)`
- 제목 계층 규칙: 한 페이지에서 `#`은 한 번만 사용하고, 하위 절은 `##`, `###` 순서로 작성함

## 2. 콜아웃(admonition)과 접기 블록(dropdown)

독자의 주의를 환기하거나 보충 설명을 숨길 때 콜론(`:::`) 펜스 문법을 사용합니다.

````markdown
:::{note} 참고 사항
핵심 배경 지식이나 부가 설명을 강조할 때 사용합니다.
:::

:::{tip} 실무 팁
작업을 더 효율적으로 수행하는 방법을 안내할 때 사용합니다.
:::

:::{warning} 주의 사항
실수하기 쉬운 조건이나 제약 사항을 알릴 때 사용합니다.
:::

:::{dropdown} 정답 및 상세 풀이 보기
클릭하여 펼칠 수 있는 접기 블록입니다.
:::
````

실제 렌더링 결과는 다음과 같습니다.

:::{note} 참고 사항
콜아웃 블록 내부에는 리스트, 코드 블록, 수식 등 다른 MyST 요소를 자유롭게 넣을 수 있습니다.
:::

:::{dropdown} 접기 블록 미리보기
연습 문제 해설이나 긴 설정 파일 예제를 접어 두면 본문의 가독성이 높아집니다.
:::

## 3. 그림(`figure`)과 교차 참조

그림에 `:name:` 라벨을 부여하면 본문에서 번호가 자동으로 매겨진 교차 참조를 만들 수 있습니다.

````markdown
```{figure} ./figures/benchmark_wall_time.png
:name: fig-example
:width: 90%
:align: center

그림 캡션 텍스트를 빈 줄 아래에 작성합니다.
```

본문에서는 [](#fig-example)처럼 참조합니다.
````

## 4. 수식(`math`)과 인라인 수식

인라인 수식은 `$...$`로 표기하며, 번호와 라벨이 필요한 블록 수식은 `{math}` 지시어를 사용합니다.

````markdown
시간 복잡도는 $O(n \log n)$입니다.

```{math}
:label: eq-speedup
S = \frac{T_{\text{baseline}}}{T_{\text{engine}}}
```

속도 향상 배수는 {eq}`eq-speedup`으로 정의합니다.
````

## 5. 탭(`tab-set`)과 카드 그리드(`grid`)

운영체제별 명령어나 언어별 코드 구현을 나란히 비교할 때 `tab-set`을 사용합니다. 중첩 지시어를 사용할 때는 바깥쪽 콜론 개수를 안쪽보다 하나 더 많게(`::::`) 작성합니다.

````markdown
::::{tab-set}
:::{tab-item} Windows (PowerShell)
```powershell
uv sync
.venv\Scripts\Activate.ps1
```
:::
:::{tab-item} Linux / macOS
```bash
uv sync
source .venv/bin/activate
```
:::
::::
````

랜딩 페이지나 요약 화면에는 `grid`와 `card` 지시어를 조합하여 시각적인 이동 경로를 구성할 수 있습니다.

````markdown
::::{grid} 1 1 2 2
:::{card} 카드 제목
:link: content/benchmark_dataframe_engines.md

카드 본문 설명을 작성합니다.
:::
::::
````

## 6. 실행 가능 코드 셀(`code-cell`)과 셀 태그

문서 프런트매터에 `kernelspec`을 선언하면 마크다운 파일 안에서 파이썬 코드를 직접 실행하고 출력을 문서에 삽입할 수 있습니다.

````markdown
```{code-cell} python
:label: cell-sample
:tags: [hide-input]

print("입력 코드는 접히고 실행 결과만 표시됩니다.")
```
````

- `hide-input`: 코드 입력은 접고 출력 결과만 기본 표시함
- `hide-output`: 코드는 표시하고 긴 출력은 접어 둠
- `remove-input`: 최종 문서에서 코드 입력을 완전히 숨기고 출력만 노출함

## 7. 참고문헌(`cite`)과 외부 문서 참조(`xref`)

`myst.yml`에 `bibliography`와 `references`를 등록해 두면 학술 인용과 외부 MyST 사이트 섹션 미리보기를 손쉽게 연결할 수 있습니다.

- BibTeX 인용: `{cite}` 역할 사용 (예: `{cite}\`feynman1965feynman\``)
- 외부 MyST 사이트 참조: `[링크 텍스트](xref:myst-guide/frontmatter)`

## 8. 자주 쓰는 CLI 명령어 요약

| 목적 | 실행 명령어 |
| --- | --- |
| 의존성 동기화 | `uv sync` |
| 실시간 웹 미리보기 | `uv run myst start` |
| 코드 실행 포함 미리보기 | `uv run myst start --execute` |
| 정적 HTML 빌드 | `uv run myst build --html` |
| 엄격 모드 링크·문법 검증 | `uv run myst build --html --strict` |
| Typst PDF 빌드 | `uv run myst build --pdf` |
| 빌드 캐시 정리 | `uv run myst clean` |
