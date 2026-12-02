# Changelog

All notable changes to `ilawyer-isli-skill` will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-02

### Added
- ISLI v2.0 Universal Skill Runtime manifest (`isli-skill.yaml`) with `config` schema and 38 tools across clients, cases, appointments, time entries, invoices, law firms, staff, and firm status summary.
- FastAPI microservice implementing `/health`, `/.well-known/isli-manifest`, and `X-Internal-Auth` JWT verification.
- Optional service-account login fallback when `LAWYER_SERVICE_EMAIL` and `LAWYER_SERVICE_PASSWORD` are configured.
- Automated `pytest` suite covering ISLI container contract, JWT authentication, manifest-to-router parity, and JSON serialization.
