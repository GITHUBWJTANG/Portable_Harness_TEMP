# Rails Harness Overlay

This directory holds the mechanical harness overlay (`Dockerfile`, `.rubocop.yml`, `.rspec`, `.mutant.yml`).

## First-time scaffold (Ruby not required on host)
```sh
uvx --from rust-just just rails-new
```
`rails-new` scaffolds Rails 8 inside `ruby:3.3` with `--skip-git --skip-test --skip`, preserving these harness files.

## Credentials
Use Rails encrypted credentials (`config/credentials.yml.enc`). Never commit `config/master.key`; pass `RAILS_MASTER_KEY` at runtime from your encrypted store or CI secret manager.
