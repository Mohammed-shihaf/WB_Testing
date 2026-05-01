.PHONY: build-stage-one up-stack down-stack

DOCKER ?= docker compose

build-stage-one:
	$(DOCKER) build

up-stack:
	$(DOCKER) up -d

down-stack:
	$(DOCKER) down

