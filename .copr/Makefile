SHELL := /bin/bash
.SHELLFLAGS := -eu -o pipefail -c
.ONESHELL:

spec ?= fvs2.spec
outdir ?= .

.PHONY: srpm
srpm:
	umask 022
	specfile="$$(realpath -e -- "$(spec)")"
	packaging="$$(dirname -- "$$specfile")"
	mkdir -p -- "$(outdir)"
	output="$$(realpath -e -- "$(outdir)")"

	if ! rpm -q --quiet golang rpm-build rpmdevtools patch tar gzip; then
	    dnf -y install golang rpm-build rpmdevtools patch tar gzip
	fi

	work="$$(mktemp -d)"
	trap 'rm -rf -- "$$work"' EXIT
	sources="$$work/SOURCES"
	mkdir -p -- "$$sources"

	nvr="$$(rpmspec -q --srpm --qf '%{NAME}-%{VERSION}' "$$specfile")"
	spectool -g -s 0 -C "$$sources" "$$specfile"
	(cd "$$sources" && sha256sum --strict -c "$$packaging/.copr/sources.sha256")

	cp -- "$$packaging"/{fix-symlink-noop-snapshots.patch,use-system-blake3.patch,test-fvs2.py,fvs2-format1-fixture.tar.gz} "$$sources/"
	tar -xf "$$sources/$$nvr.tar.gz" -C "$$work"
	(
	    cd "$$work/$$nvr"
	    patch --batch -s -p1 < "$$sources/fix-symlink-noop-snapshots.patch"
	    patch --batch -s -p1 < "$$sources/use-system-blake3.patch"
	    export GOENV=off GO111MODULE=on GOFLAGS=-modcacherw GOWORK=off GOTOOLCHAIN=local
	    export GOMODCACHE="$$work/modcache" GOCACHE="$$work/gocache"
	    go mod vendor

	    # Keep the module metadata. These sources only support upstream
	    # S3 tests and coverage tooling outside the RPM's build and checks.
	    rm -rf -- vendor/github.com/johannesboyne/gofakes3 \
	        vendor/github.com/ryszard/goskiplist \
	        vendor/go.shabbyrobe.org/gocovmerge vendor/golang.org/x/tools
	    LC_ALL=C tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner \
	        -cf - vendor | gzip -n > "$$sources/$$nvr-vendor.tar.gz"
	)

	rpmbuild -bs --define "_topdir $$work" --define "_srcrpmdir $$output" "$$specfile"
