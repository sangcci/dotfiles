# markedit

[MarkEdit](https://github.com/MarkEdit-app/MarkEdit) 설정입니다.

| File | Description |
|------|-------------|
| `Library/Containers/app.cyan.markedit/Data/Documents/settings.json` | 에디터 옵션과 확장 설정. 미리보기 본문은 `xcode`, Mermaid는 `redux`와 `redux-dark` 테마를 씁니다 |

stow 대신 절대 경로 심볼릭 링크로 연결합니다. stow가 만드는 상대 경로 링크는 MarkEdit이 읽지 못했습니다.

```zsh
D=~/Library/Containers/app.cyan.markedit/Data/Documents
rm -f $D/settings.json
ln -s ~/dotfiles/markedit/Library/Containers/app.cyan.markedit/Data/Documents/settings.json $D/settings.json
```

MarkEdit은 샌드박스 앱이라 원본 폴더 접근 권한이 필요할 수 있습니다. 설정이 적용되지 않으면 `File` > `Bookmarks` > `Add Bookmarks…`로 `~/dotfiles/markedit`을 추가하고 앱을 `Cmd+Q`로 종료한 뒤 다시 엽니다.

`editor.css`와 `styles/`에 둔 사용자 CSS는 이 환경에서 로드되지 않았습니다. 확장 스크립트(`scripts/`), 설치한 테마와 `extensions.json`은 레지스트리에서 설치하므로 관리하지 않습니다.
