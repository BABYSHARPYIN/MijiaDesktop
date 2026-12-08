.PHONY: bootstrap dev test smoke build-web build-mac icons

bootstrap:
	./scripts/agent-bootstrap.sh

dev:
	./scripts/agent-dev.sh

test smoke:
	./scripts/smoke.sh

build-web:
	./scripts/build-web.sh

build-mac:
	./scripts/build-mac.sh

icons:
	./scripts/gen-icons.py
