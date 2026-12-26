# rift

[rift](https://github.com/acsandmann/rift) 설정. AeroSpace 대체를 시험하는 중이라 Nix 매핑에는 아직 넣지 않았다.

## 시작

시스템 설정 > 데스크탑 및 Dock에서 "디스플레이에 별도의 Spaces 있음"이 켜져 있어야 한다.

```sh
brew tap acsandmann/tap
brew install rift
mkdir -p ~/.config/rift
ln -s ~/dotfiles/rift/.config/rift/config.toml ~/.config/rift/config.toml
osascript -e 'quit app "AeroSpace"'
rift service start   # 손쉬운 사용 권한 허용 필요
```

## AeroSpace로 되돌리기

`rift service start`는 로그인 시 자동 실행도 등록하므로 `uninstall`까지 해야 재부팅 후 두 WM이 함께 뜨지 않는다.

```sh
rift service stop
rift service uninstall
open -a AeroSpace
```

## AeroSpace와 다른 점

- `ctrl-alt-left/right`: 현재 모니터가 아니라 보이는 모든 디스플레이의 workspace를 순서대로 돈다.
- 마우스 이동: 모니터 전환 때만 옮기는 옵션이 없어 `mouse_follows_focus`를 껐다.
- resize: 50px이 아니라 약 5% 단위다.
- service mode `r`: workspace tree 평탄화 명령이 없어 선택한 창의 묶음 해제와 크기 균등화로 대신한다.
- service mode `backspace` (현재 창 외 모두 닫기): 대응 명령이 없다.
- 창을 화면 끝에서 더 밀면 옆 모니터로 넘어간다.
