# FVS2 для Fedora COPR

Пакет устанавливает CLI `fvs2` для управления снимками каталогов в Bottles.
Один spec используется для Fedora 44, 45 и Rawhide.

| Параметр COPR | Значение |
|---|---|
| Source type | SCM |
| Clone URL | `https://github.com/fedora-rpms/fvs2.git` |
| Committish | `main` |
| Subdirectory | пусто |
| Spec File | `fvs2.spec` |
| SRPM build method | `make_srpm` |
| Chroot для x86_64 | `fedora-44-x86_64`, `fedora-45-x86_64`, `fedora-rawhide-x86_64` |

Для локальной подготовки SRPM в Fedora установите `make`, `golang`,
`rpm-build`, `rpmdevtools`, `patch`, `tar` и `gzip`. В COPR Makefile
устанавливает отсутствующие инструменты сам.

```sh
make -f .copr/Makefile srpm spec=fvs2.spec outdir="$PWD/srpm"
```

При подготовке SRPM Makefile скачивает архив релиза, проверяет SHA-256 по
`.copr/sources.sha256` и формирует `vendor.tar.gz` из версий в `go.mod` и
`go.sum`. В chroot сборки RPM достаточно SRPM и штатных BuildRequires Fedora.
Go работает с `-mod=vendor`, `GOPROXY=off` и `GOTOOLCHAIN=local`.

BLAKE3 используется через системную `libblake3.so.0`. Go-модули FVS Core,
MinIO и CLI Builder компилируются вместе с утилитой. В RPM указаны версии
включённых Go-модулей и установлены их лицензии. При обновлении релиза
обновите SHA-256, проверьте применимость патчей и сверяйте список
`bundled(golang(...))` с выводом `go version -m` для собранного CLI.
