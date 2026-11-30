---
title: "Jupyter Book으로 나만의 서적 만들기"
subtitle: "알고리즘과 시간 복잡도 입문을 주제로 배우는 전자책 제작 튜토리얼"
---

(hands-on-tutorial)=
# Jupyter Book으로 나만의 서적 만들기

## 튜토리얼 개요 및 목표

이 튜토리얼은 초급 컴퓨터과학(computer science) 전공자가 학습한 이론과 실습 코드를 하나의 출판 품질 전자책으로 정리하는 전 과정을 안내합니다.

1. 문학적 프로그래밍(literate programming)과 재현 가능성(reproducibility) 관점에서 [Jupyter Book 2(MyST 문서 엔진 기반)](https://jupyterbook.org/)의 핵심 워크플로를 익힙니다.
2. 알고리즘과 시간 복잡도(time complexity)라는 컴퓨터과학 핵심 주제를 예시로 삼아 수식, 증명, 비교표, 퀴즈가 어우러진 미니 교재를 구성합니다.
3. 파이썬(Python) 벤치마크 코드와 다중 시나리오 그래프를 통합하여 인터랙티브 웹사이트와 학술지 스타일 PDF로 동시에 출판합니다.

---

## 왜 Jupyter Book 2를 사용할까요?

기존의 기술 문서 작성 환경에서는 이론 문서(Word, LaTeX)와 실습 코드(IDE, Notebook)가 서로 분리되어 있어, 코드를 수정할 때마다 문서 속 그래프와 수치를 수동으로 갱신해야 하는 번거로움이 있었습니다. Jupyter Book 2는 MyST(Markedly Structured Text) 문서 엔진을 통해 이러한 간극을 효과적으로 해결합니다.

1. 단일 소스 멀티 포맷(single-source multi-format): 작성한 마크다운과 노트북을 MyST 내부의 추상 구문 트리(AST)로 파싱한 뒤, 웹(HTML/React), 인쇄용(Typst/LaTeX PDF), 워드(`.docx`), JATS XML 등 다양한 형식으로 일관되게 변환합니다.
2. 실행 가능한 문서(executable books): `.md` 파일과 `.ipynb` 노트북을 자연스럽게 통합하고, 빌드 시점에 코드를 직접 실행하여 최신 그래프와 표를 문서에 자동으로 반영합니다.
3. 구조화된 교차 참조(cross-reference): 수식, 그림, 표, 코드 셀은 물론 외부 MyST 사이트의 섹션까지 마우스 오버 미리 보기(hover-preview)로 연결합니다.
4. 무료 출판 자동화: 깃허브 페이지(GitHub Pages)와 연동하여 코드를 푸시할 때마다 전자책을 자동으로 빌드하고 배포합니다.

---

## 실습 주제 및 프로젝트 구조

자료구조와 알고리즘 수업의 핵심인 정렬 알고리즘과 점근적 분석을 주제로 미니 교재를 제작합니다. 이론 문서, 다중 시나리오 벤치마크 노트북, 참고문헌 파일까지 포함하여 실제 기술 서적과 동일한 구조를 갖춥니다.

```text
algo-book/
├── myst.yml                 # 프로젝트 메타데이터, 목차, 내보내기, 외부 참조 설정
├── references.bib           # 참고문헌(BibTeX) 파일
├── intro.md                 # 책 소개 및 점근적 표기법(Big-O, Ω, Θ) 개요
├── chapters/
│   ├── 01-sorting.md        # 정렬 알고리즘 이론, 마스터 정리, 복잡도 비교표, 퀴즈
│   └── 02-benchmark.ipynb   # 입력 분포별 정렬 성능 벤치마크 및 시각화 노트북
└── _build/                  # 빌드 시 자동 생성되는 웹사이트 및 PDF 산출물
```

---

## 1단계: 개발 환경 준비 및 설치

패키지 충돌을 방지하고 의존성을 빠르게 해결하기 위해 파이썬 환경 관리자인 `uv`를 사용합니다. 벤치마크 결과를 표로 정리하고 시각화하기 위해 `pandas`, `matplotlib`, `numpy`도 함께 설치합니다.

```bash
mkdir algo-book && cd algo-book
uv init
uv add "jupyter-book>=2.0.0" matplotlib numpy pandas ipykernel
```

운영체제별 가상 환경 활성화 명령어는 다음과 같습니다.

- Windows(PowerShell): `.\.venv\Scripts\Activate.ps1`
- Linux 및 macOS: `source .venv/bin/activate`

---

## 2단계: 프로젝트 초기화 및 `myst.yml` 구성

`jupyter book init` 명령어를 실행하면 프로젝트 루트에 `myst.yml` 파일이 생성됩니다.

```bash
jupyter book init
```

Jupyter Book 2에서는 별도의 `_toc.yml` 대신 `myst.yml`의 `project.toc` 필드에 책의 구조를 선언합니다. 참고문헌(`bibliography`)과 외부 참조(`references`) 설정까지 포함하여 아래와 같이 작성합니다.

```yaml
version: 1
project:
  title: 알고리즘과 시간 복잡도 입문
  description: 초급 CS 전공자를 위한 정렬 알고리즘 이론 및 파이썬 실습서
  authors:
    - name: 홍길동
      affiliations:
        - 컴퓨터공학과
  keywords:
    - algorithms
    - time-complexity
    - computer-science
  bibliography:
    - references.bib
  references:
    guide: https://mystmd.org/guide
  toc:
    - file: intro.md
    - title: Part 1. 정렬 알고리즘과 성능 분석
      children:
        - file: chapters/01-sorting.md
        - file: chapters/02-benchmark.ipynb
site:
  template: book-theme
  options:
    folders: true
```

> 참고: `jupyter book init --write-toc` 명령을 실행하면 현재 폴더 내 `.md`와 `.ipynb` 파일을 자동으로 탐색해 목차 초안을 생성해 줍니다.

### 콘텐츠 파일 작성 시 공통 규칙

1. 모든 파일은 최상위 제목(`#`으로 시작하는 줄) 또는 프런트 매터의 `title` 필드를 반드시 포함합니다.
2. 한 페이지에서 레벨 1 제목(`#`)은 한 번만 사용합니다.
3. 하위 섹션은 `##`, `###` 순서로 계층을 건너뛰지 않고 구성합니다.
4. 파일명에 `01-sorting.md`처럼 숫자 접두사를 붙이면 파일 탐색기에서 순서가 유지되며, 웹 빌드 시 URL에서는 접두사가 자동으로 제거됩니다.

---

## 3단계: MyST Markdown으로 이론 문서 작성

### `intro.md`: 점근적 표기법과 문서 파트(part)

알고리즘의 효율성은 하드웨어나 프로그래밍 언어에 의존하지 않고, 입력 크기 $n$의 증가에 따른 연산 횟수의 증가율로 평가합니다. `intro.md`에 Big-$O$(상한), Big-$\Omega$(하한), Big-$\Theta$(밀착 한계)의 정의와 함께 MyST의 문서 파트 및 여백 주석(`margin`)을 적용해 보겠습니다.

```markdown
---
title: 알고리즘과 시간 복잡도 소개
---

# 알고리즘과 시간 복잡도 소개

+++ {"part": "abstract"}
이 책은 초급 컴퓨터과학 전공자를 위해 정렬 알고리즘의 원리와 점근적 분석(asymptotic analysis)을 파이썬 벤치마크 실습과 함께 설명합니다.
+++

:::{note} 학습 목표
1. 점근적 표기법($O, \Omega, \Theta$)의 수학적 의미를 구분할 수 있습니다.
2. 분할 정복 점화식을 마스터 정리(master theorem)로 풀이할 수 있습니다.
3. 입력 데이터 분포(랜덤, 정렬됨, 역순)에 따른 실제 실행 시간 차이를 실험으로 검증합니다.
:::

## 점근적 표기법(asymptotic notation)

입력 크기 $n$이 충분히 클 때 알고리즘의 실행 시간 $f(n)$의 증가 추세를 표현하기 위해 다음 세 가지 표기법을 사용합니다.

1. Big-$O$(점근적 상한): 어떤 양의 상수 $c$와 $n_0$가 존재하여 모든 $n \ge n_0$에 대해 $0 \le f(n) \le c \cdot g(n)$을 만족하면 $f(n) = O(g(n))$이라 합니다. 최악의 경우(worst-case) 성능을 보장할 때 주로 사용합니다.
2. Big-$\Omega$(점근적 하한): 모든 $n \ge n_0$에 대해 $0 \le c \cdot g(n) \le f(n)$을 만족하면 $f(n) = \Omega(g(n))$이라 합니다.
3. Big-$\Theta$(점근적 밀착 한계): $f(n) = O(g(n))$이면서 동시에 $f(n) = \Omega(g(n))$일 때 $f(n) = \Theta(g(n))$이라 합니다.

:::{margin}
실무에서의 표기 관습  
엄밀히는 평균이나 정확한 증가율을 $\Theta$로 표기해야 하지만, 실무와 교과서에서는 상한을 의미하는 Big-$O$ 표기를 가장 보편적으로 사용합니다.
:::
```

### `chapters/01-sorting.md`: 수식, 마스터 정리, 비교표, 퀴즈

단순한 텍스트 나열 대신 수식 라벨링(`{math}`), 정리 및 증명 박스(`{prf:theorem}`), 마크다운 표, 탭(`tab-set`), 접기/펼치기 퀴즈(`dropdown`) 등을 조합하여 교과서 수준의 이론 챕터를 작성합니다.

````markdown
---
title: 정렬 알고리즘과 점근적 분석
---

# 정렬 알고리즘과 점근적 분석

## 1. 분할 정복과 마스터 정리(master theorem)

병합 정렬(merge sort)은 배열을 절반으로 나누고 각각 정렬한 뒤 병합하는 분할 정복(divide and conquer) 전략을 사용합니다. 이 과정은 점화식 {eq}`eq:merge-sort`로 표현됩니다.

```{math}
:label: eq:merge-sort
T(n) = 2T\left(\frac{n}{2}\right) + \Theta(n)
```

분할 정복 점화식 $T(n) = aT(n/b) + f(n)$의 해는 마스터 정리를 통해 구할 수 있습니다. 병합 정렬에서는 $a=2, b=2, f(n)=\Theta(n)$이므로 $n^{\log_b a} = n^{\log_2 2} = n$이 되어 $f(n) = \Theta(n^{\log_b a})$인 경우에 해당합니다. 따라서 최종 시간 복잡도는 다음과 같습니다.

```{math}
:label: eq:merge-sort-solved
T(n) = \Theta(n \log n)
```

## 2. 주요 정렬 알고리즘 복잡도 비교

알고리즘을 선택할 때는 평균 성능뿐만 아니라 이미 정렬된 데이터(최선)와 역순 데이터(최악)에서의 동작, 그리고 추가 메모리 사용량(공간 복잡도)과 안정성(stability)을 함께 고려해야 합니다.

| 알고리즘 | 최선(best) | 평균(average) | 최악(worst) | 공간 복잡도 | 안정 정렬 여부 |
| :--- | :---: | :---: | :---: | :---: | :---: |
| 버블 정렬(bubble sort) | $O(n)$(조기 종료 시) | $O(n^2)$ | $O(n^2)$ | $O(1)$ | 안정(stable) |
| 삽입 정렬(insertion sort) | $O(n)$ | $O(n^2)$ | $O(n^2)$ | $O(1)$ | 안정(stable) |
| 병합 정렬(merge sort) | $O(n \log n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ | 안정(stable) |
| Timsort(Python 내장) | $O(n)$ | $O(n \log n)$ | $O(n \log n)$ | $O(n)$ | 안정(stable) |

## 3. 탭(tab)으로 코드 구현 비교하기

MyST의 `tab-set` 지시어를 사용하면 독자가 두 알고리즘의 구현 차이를 한눈에 비교할 수 있습니다.

::::{tab-set}

:::{tab-item} 버블 정렬(bubble sort)
```python
def bubble_sort(items):
    data = list(items)
    n = len(data)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            if data[j] > data[j + 1]:
                data[j], data[j + 1] = data[j + 1], data[j]
                swapped = True
        if not swapped:  # 이미 정렬된 경우 조기 종료 -> O(n)
            break
    return data
```
:::

:::{tab-item} 병합 정렬(merge sort)
```python
def merge_sort(items):
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid])
    right = merge_sort(items[mid:])
    return _merge(left, right)

def _merge(left, right):
    merged, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged
```
:::

::::

## 4. 개념 확인 퀴즈

:::{dropdown} Q. 거의 정렬된 10만 개의 데이터를 정렬할 때, 삽입 정렬이 병합 정렬보다 빠를 수 있는 이유는 무엇인가요?
삽입 정렬은 각 원소가 이미 제자리에 가까이 있을 때 비교 후 바로 루프를 탈출하므로 시간 복잡도가 $O(n)$에 수렴합니다. 반면 병합 정렬은 입력 상태와 무관하게 항상 분할과 병합을 수행하므로 $\Theta(n \log n)$의 연산과 추가 메모리 복사가 발생합니다.
:::
````

---

## 4단계: 다채로운 실행 코드 및 다중 시나리오 벤치마크 실습

단순히 무작위 배열 하나만 측정하는 대신, 입력 데이터의 분포(무작위, 이미 정렬됨, 역순)에 따라 이론에서 배운 최선($O(n)$)과 최악($O(n^2)$)의 경우가 실제로 어떻게 나타나는지 실험으로 검증합니다.

`chapters/02-benchmark.ipynb` 노트북을 생성하고 아래 코드 셀들을 차례대로 작성합니다.

### 셀 1: 정렬 알고리즘 구현 및 벤치마크 함수

```python
import time
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

def bubble_sort(items):
    data = list(items)
    n = len(data)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            if data[j] > data[j + 1]:
                data[j], data[j + 1] = data[j + 1], data[j]
                swapped = True
        if not swapped:
            break
    return data

def insertion_sort(items):
    data = list(items)
    for i in range(1, len(data)):
        key = data[i]
        j = i - 1
        while j >= 0 and data[j] > key:
            data[j + 1] = data[j]
            j -= 1
        data[j + 1] = key
    return data

def merge_sort(items):
    if len(items) <= 1:
        return list(items)
    mid = len(items) // 2
    left = merge_sort(items[:mid])
    right = merge_sort(items[mid:])
    merged, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i]); i += 1
        else:
            merged.append(right[j]); j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged

def measure_time(func, data):
    start = time.perf_counter()
    func(data)
    return time.perf_counter() - start
```

### 셀 2: 3가지 입력 분포별 성능 측정 및 표 출력(`#| label: tbl:benchmark-summary`)

노트북에서 생성한 Pandas DataFrame에 라벨을 붙이면 다른 마크다운 파일에서 표를 그대로 임베드할 수 있습니다.

```python
#| label: tbl:benchmark-summary
sizes = [100, 300, 600, 1000, 1500]
algorithms = {
    "Bubble Sort": bubble_sort,
    "Insertion Sort": insertion_sort,
    "Merge Sort": merge_sort,
    "Python Timsort": sorted,
}

scenarios = {
    "Random": lambda n: [random.randint(0, 10000) for _ in range(n)],
    "Already Sorted": lambda n: list(range(n)),
    "Reversed": lambda n: list(range(n, 0, -1)),
}

records = []
for sc_name, gen in scenarios.items():
    for n in sizes:
        sample = gen(n)
        for alg_name, func in algorithms.items():
            elapsed = measure_time(func, sample)
            records.append({"Scenario": sc_name, "Size": n, "Algorithm": alg_name, "Time(s)": elapsed})

df = pd.DataFrame(records)
# n=1500 기준 요약 표 출력
summary = df[df["Size"] == 1500].pivot(index="Algorithm", columns="Scenario", values="Time(s)")
summary.style.format("{:.5f} s")
```

### 셀 3: 다중 시나리오 서브플롯 및 로그 스케일 시각화(`#| label: fig:sort-benchmark`)

```python
#| label: fig:sort-benchmark
fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)

for ax, sc_name in zip(axes, scenarios.keys()):
    subset = df[df["Scenario"] == sc_name]
    for alg_name in algorithms.keys():
        alg_data = subset[subset["Algorithm"] == alg_name]
        ax.plot(alg_data["Size"], alg_data["Time(s)"], marker="o", label=alg_name)
    ax.set_title(f"Input: {sc_name}")
    ax.set_xlabel("Input Size (n)")
    ax.set_yscale("log")  # O(n^2)과 O(n log n) 차이를 명확히 보기 위한 로그 스케일
    ax.grid(True, linestyle="--", alpha=0.5)

axes[0].set_ylabel("Elapsed Time (seconds, log scale)")
axes[-1].legend(loc="upper left")
plt.suptitle("Sorting Algorithm Performance by Input Distribution", fontsize=13)
plt.tight_layout()
plt.show()
```

### 이론 문서(`01-sorting.md`)에 실행 결과 동적 임베드하기

`chapters/01-sorting.md` 하단에 아래 구문을 추가하면, 노트북에서 계산된 최신 그래프와 요약 표가 이론 문서에 자동으로 삽입됩니다.

```markdown
## 5. 실험으로 검증하는 시간 복잡도

실제 파이썬 환경에서 입력 분포에 따른 성능 차이는 [](#fig:sort-benchmark)에서 확인할 수 있습니다. 특히 `Already Sorted` 그래프에서 버블 정렬과 삽입 정렬이 $O(n)$으로 급격히 빨라지는 현상에 주목하시기 바랍니다.

![](#fig:sort-benchmark)

입력 크기 $n=1500$일 때의 정확한 측정치는 다음과 같습니다.

![](#tbl:benchmark-summary)
```

---

## 5단계: 참고문헌(BibTeX)과 외부 교차 참조(xref)

학술 교재의 신뢰도를 높이기 위해 표준 알고리즘 교재를 BibTeX으로 인용하고, 외부 MyST 문서를 교차 참조합니다.

1. 프로젝트 루트에 `references.bib` 파일을 생성합니다.

```bibtex
@book{cormen2022introduction,
  title     = {Introduction to Algorithms},
  author    = {Cormen, Thomas H. and Leiserson, Charles E. and Rivest, Ronald L. and Stein, Clifford},
  edition   = {4th},
  year      = {2022},
  publisher = {MIT Press}
}
```

2. 본문에서 `{cite}` 역할로 인용하고, `xref:`로 외부 문서를 연결합니다.

```markdown
마스터 정리의 엄밀한 증명은 CLRS 교과서 {cite}`cormen2022introduction`의 4장을 참고하시기 바랍니다.
더 자세한 MyST 그림 문법은 [MyST 가이드의 그림 항목](xref:guide#subfigure)에서 마우스 오버로 바로 확인할 수 있습니다.
```

---

## 6단계: 로컬 미리 보기 및 엄격 모드 검증

코드를 실행하면서 로컬 서버를 띄워 변경 사항을 실시간으로 확인합니다. 배포 전에는 `--strict` 옵션으로 깨진 교차 참조, 누락된 BibTeX 키, 잘못된 지시어 문법을 모두 점검합니다.

```bash
# 1. 코드 실행 포함 로컬 미리 보기 (http://localhost:3000)
jupyter book start --execute

# 2. 엄격 모드로 정적 HTML 웹사이트 빌드 검증
jupyter book build --html --strict

# 3. 빌드 캐시 및 산출물 정리
jupyter book clean
```

---

## 7단계: 학술지 스타일 PDF로 내보내기

Jupyter Book 2는 고속 조판 엔진인 Typst와 전통적인 LaTeX 템플릿을 모두 지원합니다.

1. 사용 가능한 PDF 템플릿과 필수 파트(예: `abstract`)를 조회합니다.

```bash
jupyter book templates list --pdf
jupyter book templates list --typst lapreprint-typst
```

2. `myst.yml`의 `project` 아래에 `exports` 설정을 추가합니다.

```yaml
project:
  exports:
    - format: pdf
      template: lapreprint-typst
      articles:
        - intro.md
        - chapters/01-sorting.md
```

3. PDF를 빌드하면 `_build/exports/` 폴더에 조판된 PDF 파일이 생성됩니다.

```bash
jupyter book build --pdf
```

---

## 8단계: 깃허브 페이지(GitHub Pages)로 출판하기

1. 깃허브 액션(GitHub Actions) 배포 워크플로를 자동으로 생성합니다.

```bash
jupyter book init --gh-pages
```

2. 깃허브 저장소의 Settings > Pages에서 Source를 GitHub Actions로 변경합니다.
3. 소스와 워크플로 파일을 커밋하고 푸시합니다.

```bash
git add .github/workflows/deploy.yml myst.yml references.bib intro.md chapters/
git commit -m "Add CS algorithms Jupyter Book and deploy workflow"
git push origin main
```

---

## 실습 요약 및 전체 체크리스트

- 환경 구축: `uv add "jupyter-book>=2.0.0" matplotlib numpy pandas ipykernel`로 가상 환경 구성
- 구조 설계: `myst.yml`의 `project.toc`, `bibliography`, `references`로 책의 뼈대 선언
- 이론 작성: MyST 지시어(`note`, `margin`, `math`, `tab-set`, `dropdown`)와 역할(`eq`, `cite`)로 교과서형 콘텐츠 작성
- 다중 시나리오 실습: 입력 분포별 벤치마크 수행 후 `#| label:`과 `![](#label)`로 표와 그래프를 이론 문서에 동적 임베드
- 품질 검증: `jupyter book build --html --strict`로 깨진 링크와 문법 사전 차단

---

## 도전 과제(심화 실습)

기본 전자책 빌드에 성공하셨다면 다음 과제를 통해 나만의 컴퓨터과학 교재를 확장해 보시기 바랍니다.

1. 퀵 정렬(quick sort)의 최악의 경우 재현: 첫 번째 원소를 피벗(pivot)으로 선택하는 퀵 정렬을 구현하고, `Already Sorted` 입력에서 재귀 깊이 초과(`RecursionError`) 또는 $O(n^2)$ 성능 저하가 발생하는 과정을 벤치마크에 추가해 보시기 바랍니다.
2. 공간 복잡도(메모리 사용량) 측정 추가: 파이썬 표준 라이브러리 `tracemalloc`을 사용해 제자리 정렬(in-place, $O(1)$)인 삽입 정렬과 추가 메모리가 필요한 병합 정렬($O(n)$)의 실제 메모리 피크 사용량을 비교하는 그래프를 그려 보시기 바랍니다.
3. 마크다운 노트북(`.md`)으로 전환: `02-benchmark.ipynb`의 일부 코드를 `01-sorting.md` 내부의 `{code-cell}` 블록으로 옮겨 Git Diff가 얼마나 깔끔해지는지 비교해 보시기 바랍니다.

