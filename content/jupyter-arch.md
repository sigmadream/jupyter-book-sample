---
title: Jupyter 아키텍처와 커스텀 커널 개발 가이드
subtitle: 프론트엔드, 서버, 메시징 프로토콜, 다언어 커널 및 확장 배포 구조
---

(jupyter-architecture)=
# Jupyter 아키텍처와 커스텀 커널 개발 가이드

> 주피터 노트북(Jupyter Notebook)은 단일 애플리케이션이 아니라 브라우저 기반 프론트엔드(frontend), 문서 저장과 중계를 담당하는 서버(server), 언어별 실행을 담당하는 커널(kernel)이 분리된 대화형 컴퓨팅 시스템입니다. 파이썬(Python)이 기본 커널이지만, 커널 프로토콜(Kernel Protocol)을 구현하는 별도 프로세스를 만들면 R, Julia, C++, Haskell, Scala, Java 등 거의 모든 언어를 노트북에서 사용할 수 있습니다.

## 전체 아키텍처와 핵심 구성 요소

주피터의 핵심 실행 구조는 로컬 실행과 원격 게이트웨이 실행으로 나누어 이해할 수 있습니다. 표준 로컬 환경에서는 Jupyter Server가 `jupyter_client`를 통해 언어 커널과 ZeroMQ로 직접 통신하며, 원격 및 다중 사용자 환경에서는 선택적으로 Kernel Gateway 또는 Enterprise Gateway가 중간에서 원격 커널을 중계합니다.

```text
Browser / JupyterLab / VS Code / Colab (Frontend)
              |
              | HTTP + WebSocket
              v
        Jupyter Server (로컬 실행 시 KernelManager로 직접 연결)
              |
              | (선택) HTTP / WebSocket -> Kernel Gateway / Enterprise Gateway
              | ZeroMQ + JSON 메시지 (5개 채널)
              v
   Language Kernel (Python, R, Julia, C++, ...)
              |
              v
       언어 런타임 / 인터프리터 / VM
```

브라우저, 디스크의 `.ipynb` 파일, 커널은 서로 직접 통신하지 않습니다. Jupyter Server가 이들 사이의 통신 허브 역할을 하며, 노트북 파일의 저장과 불러오기를 담당합니다. 따라서 해당 언어의 커널이 없어도 노트북 파일을 열고 편집할 수 있지만, 코드 실행은 불가능합니다.

| 구성 요소 | 주요 책임 | 예시 |
| --- | --- | --- |
| Frontend | 셀 편집, 실행 요청, 출력 표시, 키보드와 UI 처리 | Jupyter Notebook, JupyterLab, VS Code, Colab |
| Jupyter Server | HTTP API, 파일 입출력, 세션 관리, WebSocket 중계 | `jupyter server`, JupyterHub |
| Kernel Gateway(선택) | 원격 커널 프로비저닝, 다중 호스트 실행 중계 | Jupyter Kernel Gateway, Enterprise Gateway |
| Kernel | 코드 실행, 변수 상태 유지, 완성, introspection, 출력 생성 | `ipykernel`, `IRkernel`, `IJulia`, `xeus-cpp` |
| Notebook 문서 | 코드, Markdown, 메타데이터, 출력의 저장 형식 | `.ipynb` JSON 파일 |
| Kernel spec | 커널 실행 방법과 메타데이터 정의 | `kernel.json` |

### Frontend와 Server

Frontend는 사용자가 보는 인터페이스입니다. Notebook, JupyterLab, VS Code, Colab, QtConsole은 모두 같은 Kernel Protocol을 사용할 수 있으므로, 서로 다른 UI가 같은 커널에 연결될 수 있습니다.

Jupyter Server는 브라우저 요청을 받아 다음 작업을 처리합니다.

1. `.ipynb` 파일을 읽고 저장합니다.
2. Kernel 세션을 생성하거나 종료합니다.
3. 브라우저와 Kernel 사이의 메시지를 중계합니다.
4. 정적 파일, 확장 기능, 인증, 원격 접속을 관리합니다.
5. JupyterHub 환경에서는 사용자별 Server 인스턴스를 생성하고 관리합니다.

중요한 점은 Server가 코드의 의미를 해석하지 않는다는 것입니다. Server는 노트북 파일과 통신을 관리할 뿐이며, 실제 Python 코드나 R 코드를 실행하는 주체는 Kernel입니다.

### Kernel의 역할

Kernel은 특정 언어를 실행하는 독립 프로세스입니다. Python의 기본 커널은 `ipykernel`이며, IPython의 대화형 실행 엔진을 기반으로 합니다.

Kernel이 처리하는 대표 작업은 다음과 같습니다.

1. 코드 셀을 실행합니다.
2. 전역 변수, 임포트된 모듈, 열린 파일, 학습된 모델 등의 런타임 상태를 유지합니다.
3. 표준 출력과 표준 오류를 스트림으로 전달합니다.
4. 표현식 결과를 리치 출력(rich output, HTML, SVG, PNG, JSON 등)으로 반환합니다.
5. 코드 자동 완성, 도움말, 객체 검사(introspection) 요청을 처리합니다.
6. 사용자 입력이 필요한 경우 `input()` 같은 요청을 Frontend에 전달합니다.

따라서 커널을 재시작하면 노트북 파일의 코드와 출력은 남아 있지만, 메모리에 있던 변수와 모델은 사라집니다. 이는 Notebook이 문서 저장 형식이고 Kernel이 별도 실행 프로세스이기 때문입니다.

### Serverless

최근에는 백엔드 Jupyter Server 없이 브라우저만으로 동작하는 서버리스(serverless) 아키텍처인 주피터라이트(JupyterLite)도 널리 활용됩니다.

1. JupyterLite는 웹어셈블리(WebAssembly, Wasm)와 웹 워커(Web Worker)를 활용하여 언어 런타임(Pyodide, `xeus-python`, `xeus-cpp` 등)을 브라우저 샌드박스 내부에서 직접 실행합니다.
2. 프론트엔드와 인브라우저 커널은 브라우저 메시지 채널 위에서 표준 Jupyter Messaging Protocol을 에뮬레이션하여 통신하며, 파일 시스템은 브라우저의 IndexedDB나 메모리 파일 시스템(MEMFS)에 가상화됩니다.
3. 서버 인프라 없이 GitHub Pages 같은 정적 호스팅만으로 실행 가능한 교육 환경을 배포할 수 있다는 강점이 있습니다.

### Messaging Protocol

Frontend와 Kernel은 JSON 기반의 Jupyter Messaging Protocol로 통신합니다. 로컬 환경에서는 주로 ZeroMQ 소켓을 사용하고, 브라우저와 Server 사이에는 WebSocket이 사용됩니다.

#### 메시지 구조와 와이어 포맷

메시지는 논리적으로 다음 다섯 부분으로 구성됩니다.

```text
header
parent_header
metadata
content
buffers
```

- `header`: 메시지 종류(`msg_type`), 메시지 ID(`msg_id`), 세션 ID(`session`), 사용자 이름, 프로토콜 버전
- `parent_header`: 현재 메시지가 어떤 요청에 대한 응답인지 연결하는 부모 헤더
- `metadata`: 추가 확장 메타데이터
- `content`: 실행 코드, 오류, 출력, 자동 완성 후보 등 실제 페이로드
- `buffers`: 대용량 이진 데이터를 JSON 인코딩 없이 전달하기 위한 선택적 바이너리 버퍼

ZeroMQ 전송 계층에서는 라우팅 식별자 뒤에 `<IDS|MSG>` 구분자와 HMAC-SHA256 서명(signature)을 붙여 메시지 위변조를 방지합니다.

#### 5개 ZeroMQ 채널과 소켓 패턴

Jupyter Kernel은 역할이 분리된 5개의 ZeroMQ 채널을 사용합니다.

| 채널 | 방향 | Frontend 소켓 | Kernel 소켓 | 패턴 | 주요 역할 |
| --- | --- | --- | --- | --- | --- |
| Shell | Frontend -> Kernel | `DEALER` | `ROUTER` | 비동기 요청-응답 | 코드 실행, 자동 완성, 객체 검사, 실행 이력 요청 |
| Control | Frontend -> Kernel | `DEALER` | `ROUTER` | 비동기 요청-응답(고우선순위) | 커널 종료·중단, `debug_request` 디버깅 제어 |
| IOPub | Kernel -> 다수 Frontend | `SUB` | `PUB` | 발행-구독(브로드캐스트) | stdout, stderr, 실행 결과, 상태 브로드캐스트 |
| Stdin | Kernel <-> Frontend | `ROUTER` | `DEALER` | 역방향 요청-응답 | `input()` 같은 사용자 표준 입력 요청 |
| Heartbeat | 양방향 | `REQ` | `REP` | 동기 요청-응답 | 커널 프로세스 생존 확인(echo) |

1. `ROUTER`/`DEALER` 채택 이유: 전통적인 동기 `REQ`/`REP` 소켓은 송수신 순서가 엄격히 고정되어 요청이 중단되면 교착 상태에 빠지기 쉽습니다. `ROUTER`/`DEALER`는 비동기 다중화(multiplexing)를 지원하므로 커널이 여러 프론트엔드 클라이언트의 식별자를 추적하며 병렬 요청을 안전하게 처리할 수 있습니다.
2. `IOPub`의 `PUB`/`SUB` 구조: 실행 결과와 부수 효과를 구독 중인 모든 프론트엔드에 브로드캐스트하므로, 하나의 커널에 여러 프론트엔드가 동시에 연결되어 동일한 변수 상태를 공유할 수 있습니다.
3. `Control` 채널과 디버깅(`debug_request`): 무한 루프나 긴 연산으로 `Shell` 채널이 점유되어 있어도 `Control` 채널이 별도 포트와 우선순위로 동작하므로 커널 중단이나 종료 요청을 전달할 수 있습니다. 현대 커널(`ipykernel`, `xeus-python` 등)은 중단점 설정, 단계별 실행, 스택 프레임 검사 같은 DAP 기반 디버깅 메시지(`debug_request`/`debug_reply`)도 `Control` 채널로 처리합니다.
4. `Comms` 메시징(`comm_open`, `comm_msg`, `comm_close`): `ipywidgets` 같은 대화형 위젯은 프론트엔드와 커널 객체 간 양방향 상태 동기화를 위해 `Comms` 프로토콜을 사용합니다. 프론트엔드 요청은 `Shell` 채널로, 상태 갱신 브로드캐스트는 `IOPub` 채널로 전달됩니다.

### 실행 흐름 예시

사용자가 다음 셀을 실행한다고 가정합니다.

```python
x = 41
x + 1
```

실행 흐름은 다음과 같습니다.

1. 브라우저의 JupyterLab이 `execute_request` 메시지를 Server로 보냅니다.
2. Server가 이를 Kernel(또는 원격 환경의 Kernel Gateway)로 전달합니다.
3. Kernel이 `IOPub`으로 `status: busy`를 브로드캐스트하고 코드를 실행합니다.
4. `x = 41`은 커널의 전역 네임스페이스에 저장됩니다.
5. `x + 1`의 결과인 `42`는 `IOPub`의 `execute_result` 메시지로 브로드캐스트되고, `Shell`로 `execute_reply`가 반환됩니다.
6. Server가 이를 브라우저로 전달하고, Frontend가 셀 아래에 출력하며 `status: idle`로 복귀합니다.
7. 노트북을 저장하면 코드와 출력이 `.ipynb` JSON에 기록됩니다.

## Notebook 문서 형식(`.ipynb`)

`.ipynb`는 JSON 기반 문서입니다. 여기에는 코드, Markdown, 메타데이터, 실행 횟수, 출력, 첨부 이미지 등이 저장됩니다.

```json
{
  "cells": [
    {
      "cell_type": "code",
      "execution_count": 1,
      "metadata": {},
      "outputs": [
        {
          "data": {
            "text/plain": ["42"]
          },
          "execution_count": 1,
          "metadata": {},
          "output_type": "execute_result"
        }
      ],
      "source": ["x = 41\n", "x + 1"]
    }
  ],
  "metadata": {
    "kernelspec": {
      "display_name": "Python 3",
      "language": "python",
      "name": "python3"
    },
    "language_info": {
      "name": "python"
    }
  },
  "nbformat": 4,
  "nbformat_minor": 5
}
```

`kernelspec`은 이 노트북이 어떤 커널을 사용하는지 기록합니다. `language_info`는 언어 이름, 버전, 파일 확장자, MIME 타입 등을 제공합니다. 이 정보는 노트북을 다른 사람의 환경에서 열 때 어떤 커널을 선택해야 하는지 판단하는 근거가 됩니다.

## 다언어 커널 지원과 대표 커널 생태계

Jupyter가 Python 전용 도구가 아닌 이유는 Kernel Protocol이 언어 중립적이기 때문입니다. 새 언어를 지원하려면 해당 언어로 다음 기능을 수행하는 커널을 만들면 됩니다.

- Jupyter 메시지 해석
- 사용자 코드 실행 및 런타임 상태 유지
- 실행 결과, 오류, 출력, 자동 완성 정보의 메시지 반환
- `kernel.json`을 통한 커널 등록

### 커널 구현 방식 비교

공식 문서는 커널 구현 방식을 세 가지로 구분합니다.

| 방식 | 설명 및 적합한 경우 | 구현 범위 및 장점 | 난이도 | 예시 |
| --- | --- | --- | --- | --- |
| Python wrapper kernel | IPython의 통신 계층을 재사용하고 실제 실행 부분만 구현(Python 바인딩 또는 subprocess 제어 가능 시 적합) | `do_execute` 중심의 언어별 로직만 구현, 개발 속도가 빠르고 Python 생태계 재사용 가능 | 낮음 | `bash_kernel`, `octave_kernel` |
| Native kernel | 통신과 실행을 모두 대상 언어로 직접 구현(대상 언어 생태계에 깊이 통합 필요 시 적합) | 메시징, ZeroMQ, 실행, 완성, introspection 전체 구현, 언어 생태계와 자연스럽게 통합 | 높음 | `IJulia`, `IHaskell` |
| Xeus 기반 kernel | C++로 Kernel Protocol을 구현한 Xeus 라이브러리 활용(C/C++ API 제공 언어에 적합) | `xinterpreter`의 언어별 메서드 구현, Python 런타임 비의존 및 WebAssembly(JupyterLite) 이식 유리 | 중간 | `xeus-cpp`, `xeus-cling`, `xeus-sql` |

Xeus는 Jupyter Kernel Protocol을 구현한 C++ 라이브러리입니다. 따라서 C++ 인터프리터나 C API를 제공하는 언어는 Xeus를 활용해 비교적 쉽게 Jupyter 커널을 만들 수 있습니다.

### 대표 언어 커널 목록

| 언어 | 커널 | 특징 |
| --- | --- | --- |
| Python | `ipykernel` | 공식 기본 커널, IPython 기반, 가장 넓은 생태계 |
| R | `IRkernel` | R의 대화형 실행, ggplot2 및 tidyverse 생태계와 연동 |
| Julia | `IJulia` | Julia 런타임 기반의 네이티브 커널, 수치 계산과 과학 컴퓨팅에 적합 |
| C++ | `xeus-cpp`, `xeus-cling` | LLVM `clang-repl` 기반 차세대 `xeus-cpp`(JupyterLite Wasm 지원) 및 Cling 기반 `xeus-cling` |
| SQL | `xeus-sql` | SQL 문을 대화형으로 실행하는 Xeus 기반 커널 |
| Haskell | `IHaskell` | Haskell용 네이티브 커널 계열, GHC와 Haskell 라이브러리 활용 |
| Scala | `Almond` 또는 `Ganymede` | JVM 생태계와 Scala 코드를 Notebook에서 실행 |
| Java | `IJava` | JShell 기반 Java 커널 |
| JavaScript 또는 TypeScript | `tslab`, Deno 커널 | Node.js 또는 Deno 런타임 기반 실행 |
| Elixir 또는 Erlang | `IElixir`, `IErlang` | BEAM 계열 언어의 대화형 실행 |
| Lua | `Lua Kernel` | Lua 인터프리터를 Notebook에서 실행 |

공식 문서는 이러한 커널 중 상당수가 커뮤니티가 유지보수하며, 안정성과 기능은 커널마다 다를 수 있다고 명시합니다. 따라서 연구나 교육 환경에서는 커널의 최근 릴리스, 의존성, 설치 방법, 유지보수 상태를 함께 확인하는 것이 좋습니다.

### 언어별 커널 사용 예시

#### R 커널 예시

R을 Notebook에서 사용하려면 R 환경에 `IRkernel`을 설치하고 Jupyter에 등록합니다. 공식 문서도 R이나 Julia처럼 Python 외 언어를 사용하려면 추가 커널 설치가 필요하다고 설명합니다.

```r
install.packages("IRkernel")
IRkernel::installspec(user = TRUE)
```

설치 후 JupyterLab 또는 Notebook에서 새 노트북을 만들 때 R 커널을 선택할 수 있습니다.

```r
x <- c(1, 2, 3, 4)
mean(x)
```

이 코드는 R 커널에서 실행되며, 결과는 Notebook 셀 아래에 표시됩니다. Python 커널과 마찬가지로 R 커널도 자체 프로세스이므로 R의 전역 환경, 패키지, 그래프 장치 상태를 유지합니다.

#### Julia 커널 예시

Julia는 `IJulia`를 통해 Notebook과 연결됩니다.

```julia
using Pkg
Pkg.add("IJulia")
```

설치 후 새 노트북에서 Julia 커널을 선택합니다.

```julia
using LinearAlgebra

A = [1 2; 3 4]
det(A)
```

`IJulia`는 통신과 실행을 Julia로 구현한 네이티브 커널에 가까운 방식입니다. 따라서 Julia의 JIT 컴파일, 다중 스레딩, 패키지 관리, 배열 연산을 Notebook 환경에서 비교적 자연스럽게 사용할 수 있습니다.

#### C++ 커널 예시

C++의 경우 Xeus 기반 `xeus-cling`과 LLVM `clang-repl`(`CppInterOp`)을 사용하는 차세대 `xeus-cpp`가 대표적입니다. 인터프리터가 C++ 구문을 즉시 평가하고 Xeus가 Jupyter Kernel Protocol 구현을 담당합니다. 특히 `xeus-cpp`는 `emscripten-forge`를 통해 WebAssembly로 컴파일되어 JupyterLite 브라우저 환경에서도 실행할 수 있습니다.

```cpp
#include <iostream>
#include <vector>

std::vector<int> xs = {1, 2, 3};
int sum = 0;

for (int x : xs) {
    sum += x;
}

std::cout << sum << std::endl;
```

이 방식은 컴파일러 기반 언어도 Notebook의 즉시 피드백 루프에 넣을 수 있게 합니다. 다만 커널이 언어 런타임과 컴파일러 인프라를 함께 관리하므로, 설치 복잡도와 메모리 사용량은 Python 커널보다 높을 수 있습니다.

## 아키텍처의 확장성, 한계 및 실무 설계 관점

### 강점

- UI와 실행 엔진 분리로 다양한 Frontend가 같은 Kernel을 공유 가능
- 언어 중립적 Kernel Protocol을 통한 Python 외 다언어 확장
- 하나의 Kernel에 여러 Frontend 동시 연결 및 상태 공유
- JSON 기반 노트북 형식으로 프로그래밍 방식의 생성, 수정, 검증 용이
- `nbconvert` 및 MyST(Jupyter Book 2)를 통한 HTML, LaTeX, Typst PDF 등 다양한 형식 변환

### 한계

- 커널 메모리 상태와 Frontend 문서 상태의 분리로 인한 비순차 셀 실행 및 재현성 문제
- `.ipynb` 내부에 출력과 이미지가 포함되어 Git diff 가독성 저하 및 저장소 크기 증가
- 언어별 커뮤니티 커널 간의 품질 및 유지보수 수준 편차
- 원격 실행, 다중 사용자, 보안, 자원 격리를 위한 JupyterHub 및 컨테이너 기반 배포 필요

### 연구·교육 및 실무 설계 관점

연구와 교육 환경에서는 다음 구조가 특히 유용합니다.

1. 데이터 탐색과 프로토타이핑은 Notebook에서 수행합니다.
2. 재사용 로직은 언어별 모듈(`src/`)로 분리합니다.
3. 데이터와 모델은 노트북 외부에 저장합니다.
4. 의존성은 lock 파일(`uv.lock` 등)과 컨테이너 이미지로 고정합니다.
5. 다언어 실험은 언어별 커널을 분리하되, 데이터 교환은 Parquet, Arrow, JSON, REST API 등 명시적 인터페이스로 수행합니다.
6. 장기 실행 작업은 Notebook 대신 CLI, Airflow, Kubernetes Job 등으로 이관합니다.

Jupyter의 본질은 단순한 노트북 파일이 아니라, 언어별 Kernel을 표준 메시징 프로토콜로 연결하는 대화형 컴퓨팅 플랫폼입니다. 이 관점에서 보면 Python은 기본 구성 요소일 뿐이며, R, Julia, C++, Haskell, Scala 등도 동등한 실행 엔진으로 통합할 수 있습니다.

## 실습: 사용자 커널 만들기

> 시작점은 Echo 커널입니다. 여기에 자신만의 언어 해석기, DSL 평가기, 도메인 특화 명령 처리기를 넣으면 실질적인 커스텀 커널이 됩니다. 반대로 Haskell, OCaml, Scala처럼 자체 런타임과 풍부한 개발 도구를 갖춘 언어에는 Xeus 또는 네이티브 커널 방식이 더 적합합니다.

### 커널 등록 구조와 시작 과정

커널은 일반적으로 `kernel.json`으로 등록됩니다. 이 파일은 Jupyter가 어떤 명령으로 커널을 시작할지 알려줍니다.

```json
{
  "argv": [
    "python",
    "-m",
    "ipykernel_launcher",
    "-f",
    "{connection_file}"
  ],
  "display_name": "Python 3",
  "language": "python"
}
```

`{connection_file}`은 Server와 Kernel이 서로를 찾고 통신하기 위한 연결 정보를 담은 파일 경로로 치환됩니다. 여기에는 포트, 인증 키, 전송 방식, 세션 식별자 등이 포함됩니다. 다른 언어 커널도 같은 원리로 동작하여 R 실행 파일, Julia 런타임, Xeus 기반 바이너리를 호출합니다.

커스텀 커널이 시작될 때 일어나는 과정은 다음과 같습니다.

1. Jupyter가 `kernel.json`의 `argv`를 실행합니다.
2. `{connection_file}` 자리에 실제 연결 파일 경로를 넣어 전달합니다.
3. 커널은 연결 파일에서 전송 방식, IP, 포트, 인증 키를 읽습니다.
4. 커널은 `shell`, `control`, `stdin`, `iopub`, `heartbeat`에 해당하는 ZeroMQ 소켓을 설정합니다.
5. 커널은 이벤트 루프에 들어가 메시지를 기다립니다.
6. `execute_request`를 받으면 코드를 실행하고 결과를 `iopub`으로 보냅니다.
7. `heartbeat` 메시지는 즉시 되돌려 커널이 살아 있음을 알립니다.

연결 파일의 실제 JSON 형식은 다음과 같습니다.

```json
{
  "control_port": 50160,
  "shell_port": 57503,
  "transport": "tcp",
  "signature_scheme": "hmac-sha256",
  "stdin_port": 52597,
  "hb_port": 42540,
  "ip": "127.0.0.1",
  "iopub_port": 40885,
  "key": "..."
}
```

각 커널마다 포트는 무작위로 선택되며, 메시지는 HMAC-SHA256 기반 서명으로 보호됩니다. 이는 같은 시스템의 다른 사용자가 임의로 커널에 코드를 보내는 것을 막기 위한 보안 장치입니다.

### 커스텀 커널 만들기: Python Wrapper Kernel

커스텀 Jupyter 커널을 가장 빠르게 만드는 방법은 IPython의 통신 계층을 재사용하는 Python wrapper kernel입니다. 커스텀 커널 프로젝트는 최소한 커널 코드와 `kernelspec/kernel.json`으로 구성됩니다.

```text
my_kernel/
  my_kernel/
    __init__.py
    kernel.py
  kernelspec/
    kernel.json
  pyproject.toml
```

`display_name`은 UI에 보이는 이름이고, `language`는 노트북과 커널을 연결할 때 사용하는 언어 식별자입니다. 커널 디렉터리 이름은 ASCII 문자, 숫자, 하이픈, 마침표, 밑줄만 사용해야 합니다.

#### 가장 간단한 예제: Echo 커널

먼저 입력을 그대로 출력하는 Echo 커널을 작성합니다. IPython의 메시징과 커널 실행 구조를 재사용하므로 ZeroMQ 메시지 파싱이나 포트 관리를 직접 구현할 필요가 없습니다.

`my_kernel/kernel.py`를 다음과 같이 작성합니다.

```python
from ipykernel.kernelbase import Kernel


class EchoKernel(Kernel):
    implementation = "Echo"
    implementation_version = "1.0"
    language = "echo"
    language_version = "0.1"
    banner = "Echo kernel"

    language_info = {
        "name": "echo",
        "mimetype": "text/plain",
        "file_extension": ".echo",
    }

    def do_execute(
        self,
        code,
        silent,
        store_history=True,
        user_expressions=None,
        allow_stdin=False,
    ):
        if not silent:
            self.send_response(
                self.iopub_socket,
                "stream",
                {
                    "name": "stdout",
                    "text": code,
                },
            )

        return {
            "status": "ok",
            "execution_count": self.execution_count,
            "payload": [],
            "user_expressions": {},
        }


def main():
    from ipykernel.kernelapp import IPKernelApp

    IPKernelApp.launch_instance(kernel_class=EchoKernel)


if __name__ == "__main__":
    main()
```

`do_execute`는 Frontend가 코드 셀을 실행할 때 호출되는 핵심 메서드입니다. `send_response`의 첫 번째 인자가 `self.iopub_socket`인 이유는 출력이 여러 Frontend에 브로드캐스트되기 때문입니다. 표준 출력은 `stream` 메시지로, 오류는 `error` 메시지로, 표현식 결과는 `execute_result` 메시지로 전송합니다.

#### 패키지 진입점과 `kernel.json` 등록

`my_kernel/__init__.py`는 비워 두고, `pyproject.toml`에 의존성과 진입점을 등록합니다.

```toml
[project]
name = "my-kernel"
version = "0.1.0"
dependencies = [
  "ipykernel>=6"
]

[project.scripts]
my-kernel = "my_kernel.kernel:main"
```

`kernelspec/kernel.json`의 `argv`는 다음과 같이 설정합니다.

```json
{
  "argv": [
    "python",
    "-m",
    "my_kernel.kernel",
    "-f",
    "{connection_file}"
  ],
  "display_name": "Echo",
  "language": "echo"
}
```

`kernel.json`을 Jupyter가 찾는 경로에 설치하고 확인합니다.

```bash
jupyter kernelspec install --user ./kernelspec
jupyter kernelspec list
```

- 사용자별 설치 경로(Linux 기준): `~/.local/share/jupyter/kernels/<kernel-name>/kernel.json`
- 시스템 전체 설치 경로(Linux 기준): `/usr/share/jupyter/kernels/<kernel-name>/kernel.json`
- 검색 우선순위: 사용자 위치가 시스템 위치보다 우선하며, `JUPYTER_PATH` 환경 변수로 추가 검색 경로 지정 가능

#### 실행 및 테스트

터미널 콘솔에서 먼저 동작을 검증한 뒤 JupyterLab이나 Notebook의 커널 메뉴에서 Echo 커널을 선택하여 테스트합니다.

```bash
jupyter console --kernel echo
```

테스트 셀에 `hello, custom kernel`을 입력하면 Echo 커널이 동일한 문자열을 그대로 표준 출력으로 반환합니다.

### 실용적인 커널 기능 확장과 계산기 예제

실제 커널은 `do_execute` 외에도 다음 메서드를 선택적으로 재정의하여 완성도를 높입니다.

| 기능 | 구현 메서드 | 설명 |
| --- | --- | --- |
| 코드 실행 | `do_execute` | 코드 해석, 실행, 출력 반환 |
| 자동 완성 | `do_complete` | 커서 위치 기준 후보 제안 |
| 객체 검사 | `do_inspect` | 함수 시그니처, 문서, 소스 코드 제공 |
| 코드 완결성 판단 | `do_is_complete` | 콘솔에서 추가 입력이 필요한지 판단 |
| 실행 이력 | `do_history` | 이전 입력과 출력 검색 |
| 종료 처리 | `do_shutdown` | 자원 정리와 종료 |
| 사용자 입력 | `allow_stdin` 및 stdin 메시지 | `input()` 같은 상호작용 지원 |

#### 예제: 간단한 계산기 커널

수식을 평가하고 정상 결과(`execute_result`)와 오류(`error`)를 프로토콜 규격에 맞게 구분하여 전송하는 계산기 커널 예제입니다.

```python
import ast
from ipykernel.kernelbase import Kernel


class CalcKernel(Kernel):
    implementation = "Calc"
    implementation_version = "0.1"
    language = "calc"
    banner = "Simple arithmetic kernel"

    language_info = {
        "name": "calc",
        "mimetype": "text/x-python",
        "file_extension": ".calc",
    }

    def do_execute(self, code, silent, **kwargs):
        try:
            node = ast.parse(code, mode="eval")
            result = eval(compile(node, "<calc>", "eval"))
            text = str(result)
            status = "ok"
            exc_info = None
        except Exception as exc:
            text = f"{type(exc).__name__}: {exc}"
            status = "error"
            exc_info = exc

        if not silent:
            if status == "ok":
                self.send_response(
                    self.iopub_socket,
                    "execute_result",
                    {
                        "execution_count": self.execution_count,
                        "data": {"text/plain": text},
                        "metadata": {},
                    },
                )
            else:
                self.send_response(
                    self.iopub_socket,
                    "error",
                    {
                        "ename": type(exc_info).__name__,
                        "evalue": str(exc_info),
                        "traceback": [text],
                    },
                )

        if status == "error":
            return {
                "status": "error",
                "execution_count": self.execution_count,
                "ename": type(exc_info).__name__,
                "evalue": str(exc_info),
                "traceback": [text],
            }

        return {
            "status": "ok",
            "execution_count": self.execution_count,
            "payload": [],
            "user_expressions": {},
        }


if __name__ == "__main__":
    from ipykernel.kernelapp import IPKernelApp

    IPKernelApp.launch_instance(kernel_class=CalcKernel)
```

위 예제의 `eval`은 학습용 데모일 뿐이며, 실제 커널에서는 절대 신뢰할 수 없는 입력에 사용하면 안 됩니다. 실제 구현에서는 AST 노드 화이트리스트 평가, 샌드박스, 제한된 연산 집합, 별도 프로세스 격리 등을 적용해야 합니다.

#### subprocess 기반 wrapper의 장단점

Bash, R, Octave, Java처럼 REPL이나 CLI를 제공하는 언어는 `subprocess`를 통해 실행할 수 있습니다. 구현은 빠르지만 다음 한계가 존재합니다.

- 표준 출력만 캡처하므로 풍부한 객체 표현(MIME 리치 출력) 구현이 어려움
- 실행 중 내부 상태를 정확히 파악하기 어려움
- 자동 완성과 introspection을 별도 구현해야 함
- 프로세스 종료, 타임아웃, 인코딩, 비대화형 실행을 직접 관리해야 함

반면 대상 언어가 Python 바인딩을 제공하면, wrapper kernel이 해당 바인딩을 호출해 더 정확한 결과와 오류 정보를 얻을 수 있습니다. 공식 문서도 Python 바인딩이 있는 언어 또는 REPL을 tty로 제어할 수 있는 언어에 wrapper kernel이 적합하다고 설명합니다.

### Xeus로 네이티브 커널 만들기

Xeus는 Jupyter Kernel Protocol을 C++로 구현한 라이브러리입니다. 개발자는 메시징, ZeroMQ, 인증, 메시지 직렬화를 직접 구현하지 않고 언어별 실행 로직에 집중할 수 있습니다.

기본 구조는 `xeus::xinterpreter`를 상속하고 다음 가상 메서드를 구현하는 것입니다([github](https://github.com/jupyter-xeus/xeus)).

```cpp
void configure_impl() override;

void execute_request_impl(
    send_reply_callback cb,
    execution_counter counter,
    const xeus::buffer_sequence& input
) override;

void complete_request_impl(
    send_reply_callback cb,
    const std::string& code,
    int cursor_pos
) override;

void inspect_request_impl(
    send_reply_callback cb,
    const std::string& code,
    int cursor_pos,
    int detail_level
) override;

void is_complete_request_impl(
    send_reply_callback cb,
    const std::string& code
) override;

void kernel_info_request_impl(send_reply_callback cb) override;

void shutdown_request_impl(send_reply_callback cb) override;
```

Xeus 기반 커널은 단순히 텍스트 출력을 캡처하는 방식보다 대상 언어의 네이티브 API에 직접 연결할 수 있다는 장점이 있습니다. 따라서 자동 완성, 타입 정보, 객체 구조, 오류 위치 같은 풍부한 정보를 제공하기 쉽습니다([github](https://github.com/jupyter-xeus/xeus)).

Xeus 기반 커널의 `kernel.json`은 보통 다음 형태입니다([xeus.readthedocs](https://xeus.readthedocs.io/en/latest/kernel_implementation.html)).

```json
{
  "display_name": "my_kernel",
  "argv": [
    "/path/to/my_kernel",
    "-f",
    "{connection_file}"
  ],
  "language": "mylang"
}
```

### 패키징과 배포

개인 실험용이라면 `jupyter kernelspec install --user`로 충분합니다. 배포 가능한 커널을 만들려면 Python 패키지에 `kernel.json`과 아이콘을 포함시키고, 패키지 설치 시 `share/jupyter/kernels/` 아래에 자동 배치되도록 구성합니다.

공식 문서는 `echo_kernel` 예제처럼 Hatch(`hatchling`) 빌드 백엔드를 사용해 `kernel.json`과 커널 아이콘을 `shared-data`로 패키징하는 방식을 권장합니다.

```text
my-kernel/
  pyproject.toml
  src/
    my_kernel/
      __init__.py
      kernel.py
  kernelspec/
    kernel.json
    logo-32x32.png
    logo-64x64.png
```

`pyproject.toml`의 Hatch `shared-data` 설정 예시는 다음과 같습니다.

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel.shared-data]
"kernelspec" = "share/jupyter/kernels/my_kernel"
```

이 설정을 적용하면 사용자가 `uv add my-kernel` 또는 `pip install my-kernel`을 실행할 때 가상환경의 `share/jupyter/kernels/my_kernel/` 경로에 `kernel.json`과 아이콘이 자동으로 설치되어 별도의 `jupyter kernelspec install` 단계가 필요 없습니다.

