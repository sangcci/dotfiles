# wallpaper-theme

macOS 배경화면을 바꾸면 터미널, 에디터, CLI 도구의 색도 배경화면에 어울리게 자동으로 바뀐다. 따로 고를 테마는 없고, 색은 모두 배경화면에서 가져온다.

## 필요한 도구

| 도구 | 용도 | 설치 |
|------|------|------|
| macOS | 배경화면 설정을 읽음 | |
| Python 3.9 이상 | `theme-sync` 실행 | macOS 기본 `/usr/bin/python3`로 충분함. 테스트는 3.11 이상이 필요함 |
| `sips` | 이미지를 줄이고 픽셀을 읽음 | macOS에 기본으로 들어 있음 |
| nix-darwin, Home Manager | 실행 파일 연결과 launchd 자동 실행 등록 | [`nix/`](../nix/README.md) 참고 |

Python 패키지는 따로 설치하지 않는다. 테마를 적용할 프로그램은 설치한 것만 쓰고, 설정 폴더가 없는 프로그램은 건너뛴다.

## 설치

이 패키지는 다른 패키지와 달리 stow가 아니라 nix-darwin으로 연결한다. 배경화면이 바뀔 때 자동으로 실행하려면 launchd 작업도 함께 등록해야 하기 때문이다. 다음 명령을 실행하면 nix-darwin이 `~/.local/bin/theme-sync`를 연결하고 launchd 작업을 등록한다.

```zsh
sudo darwin-rebuild switch --flake ~/dotfiles/nix/.config/nix
```

자동 실행 없이 명령만 쓰려면 stow로 실행 파일만 연결할 수도 있다. `.stow-local-ignore`가 코드와 테스트를 제외하므로 `~/.local/bin/theme-sync`만 연결된다.

```zsh
cd ~/dotfiles
stow wallpaper-theme
```

## 사용법

배경화면을 바꾸면 테마가 자동으로 바뀐다. 직접 실행할 때는 다음 명령을 쓴다.

```zsh
theme-sync                          # 배경화면이 바뀌었으면 테마를 다시 만듦
theme-sync --force                  # 바뀌지 않았어도 다시 만듦
theme-sync --print ~/Pictures/a.jpg # 파일은 건드리지 않고 이 사진으로 만든 색만 보여 줌
```

처음 한 번은 다음 두 가지를 설정해야 한다.

- Rex: 설정의 General에서 Remote Control을 켬
- Claude Code: `/theme`에서 `custom:wallpaper`를 고름

## 적용되는 프로그램

| 프로그램 | 새 색이 보이는 시점 |
|----------|---------------------|
| Rex, Kitty, Neovim, Zed | 바로 |
| Ghostty | 설정을 다시 불러올 때 |
| fzf, bat, tuicr | 다음에 실행할 때 |
| yazi, ZQLZ | 다시 시작할 때 |
| Claude Code | 처음 한 번 `/theme`에서 골라 두면 이후 자동으로 따라감 |

각 프로그램은 자기 테마 기능으로 `wallpaper`라는 테마를 쓴다. 예를 들어 Neovim은 `:colorscheme wallpaper`를, Ghostty는 `theme = wallpaper`를 쓴다.

## 동작 방식

배경화면이 바뀌면 다음 다섯 단계가 차례로 일어난다.

```mermaid
flowchart LR
    change([배경화면 변경]) --> find["1. 배경화면<br/>이미지 찾기"]
    find --> colors["2. 이미지에서<br/>색 뽑기"]
    colors --> palette["3. 테마 색<br/>정하기"]
    palette --> files["4. 프로그램마다<br/>테마 파일 쓰기"]
    files --> reload["5. 열려 있는 앱에<br/>바로 적용"]
```

1. macOS의 배경화면 설정 파일을 읽어 지금 배경화면의 이미지 파일을 찾는다.
2. 이미지를 작게 줄인 뒤 픽셀 색을 읽고, 비슷한 색끼리 묶어 대표 색 10개를 고른다.
3. 대표 색으로 배경, 글자, 강조색, 빨강과 초록 같은 터미널 색을 정한다.
4. 프로그램마다 준비한 템플릿에 색을 채워 각 프로그램이 읽는 위치에 저장한다.
5. Rex, Kitty, Neovim처럼 실행 중에 테마를 바꿀 수 있는 앱에 새 테마를 바로 적용한다.

macOS는 배경화면과 관계없는 설정이 바뀔 때도 이 과정을 실행한다. 그래서 `theme-sync`는 이미지가 지난번과 같으면 1단계 뒤에 바로 끝난다.

### 색을 고르는 기준

- 배경은 배경화면에서 가장 많이 쓰인 색을 아주 어둡게 만든 색이다. 밝은 배경화면이어도 테마는 어둡다.
- 강조색은 배경화면에서 가장 눈에 띄는 색이다. 흑백에 가까운 배경화면이면 검은 바탕 위의 크림색 달처럼 옅게라도 색이 있는 부분에서 가져온다.
- 빨강, 초록 같은 터미널 색은 원래 색을 지키면서 배경화면 색 쪽으로 조금만 기운다. 오류는 여전히 빨갛게 보인다.
- 글자 색은 배경과 대비가 4.5:1 이상이다. 웹 접근성 기준(WCAG)에서 글자를 읽기 쉽다고 보는 값이다.

## 테마가 바뀌지 않을 때

먼저 로그 `~/Library/Logs/wallpaper-theme.log`를 확인한다. 이미지를 찾지 못했거나 앱 적용에 실패하면 이유가 여기에 남는다.

배경화면 종류에 따라 자동으로 바뀌지 않는 경우가 있다.

| 배경화면 | 자동 적용 | 이유 |
|----------|-----------|------|
| 직접 고른 사진, Aerial | 됨 | 이미지 파일이 있음 |
| Tahoe, Sequoia | 됨 | macOS에 들어 있는 이미지를 씀 |
| Sonoma, Dynamic | 안 됨 | macOS가 자동 실행 작업에는 이미지를 숨김. `theme-sync`를 직접 실행하면 됨 |
| Macintosh, Gradient | 안 됨 | 화면에 바로 그리는 배경화면이라 이미지 파일이 없음 |

이미지를 찾지 못하면 `theme-sync`는 테마를 바꾸지 않고 그대로 둔다.

Rex만 바뀌지 않으면 Remote Control이 켜져 있는지 확인한다.

## 코드 구조

이 패키지는 표준 Python 프로젝트 구조(src 레이아웃)를 따른다. 표준 라이브러리와 macOS 기본 명령 `sips`만 쓰므로 따로 설치할 것이 없다.

```text
wallpaper-theme/
├── pyproject.toml          # 프로젝트 정보
├── .local/bin/theme-sync   # 실행 파일. src의 코드를 바로 실행함
├── src/wallpaper_theme/
│   ├── cli.py              # 명령 인자를 읽고 단계를 차례로 실행
│   ├── wallpaper.py        # 1단계: 배경화면 이미지 찾기
│   ├── pixels.py           # 2단계: 이미지 픽셀 읽기
│   ├── palette.py          # 2, 3단계: 대표 색 고르기와 테마 색 정하기
│   ├── color.py            # 색 계산
│   ├── output.py           # 4단계: 템플릿에 색 채우기와 파일 저장
│   ├── apps.py             # 5단계: 열려 있는 앱에 적용
│   └── templates/          # 프로그램마다 테마 템플릿 하나
└── tests/                  # 파일마다 테스트 하나. test_wallpaper.py처럼 씀
```

nix-darwin이 실행 파일을 `~/.local/bin`에 연결하고, 배경화면이 바뀔 때 `theme-sync`를 실행하는 launchd 작업을 등록한다. 설정은 `nix/.config/nix/modules/home/darwin.nix`에 있다.

### 프로그램 추가

1. `src/wallpaper_theme/templates/`에 템플릿을 만든다. `{{bg}}`처럼 색 이름을 쓰면 `#1b1d22` 같은 값으로 바뀐다. `#` 없이 필요하면 `{{bg|strip}}`을 쓴다.
2. `output.py`의 `TARGETS`에 템플릿 이름과 저장 위치를 추가한다.
3. 테스트를 실행한다. 새 템플릿에 잘못된 색 이름이 있거나 JSON, TOML 문법이 깨지면 테스트가 실패한다.

### 테스트

```zsh
cd wallpaper-theme
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

테스트는 임시 폴더에 가짜 배경화면 설정과 홈 디렉터리를 만들어 쓰므로 실제 테마를 바꾸지 않는다. `sips`를 실행할 수 없는 환경에서는 `sips`를 쓰는 테스트 하나를 건너뛴다.
