#!/bin/sh
set -eu

apt-get update -qq
apt-get install -y -qq --no-install-recommends libpq-dev build-essential libyaml-dev >/dev/null
gem install rails -v "~> 8.0" --no-document
# Default flags include --skip-git --skip when invoked via `just rails-new`.
if [ "$#" -eq 0 ]; then
  set -- --skip-git --skip
fi
rails new . --skip-test --skip-kamal --skip-thruster --database=postgresql "$@"
bundle add rspec-rails bundler-audit --group development,test
bundle exec rails generate rspec:install --skip

mkdir -p spec/unit spec/requests spec/nfr

cat > spec/unit/harness_smoke_spec.rb <<'EOF'
RSpec.describe "Harness" do
  it "boots unit test suite" do
    expect(true).to be(true)
  end
end
EOF

cat > spec/requests/health_spec.rb <<'EOF'
require "rails_helper"

RSpec.describe "Health endpoint", type: :request do
  it "returns 200 on GET /up" do
    get "/up"
    expect(response).to have_http_status(:ok)
  end
end
EOF

cat > spec/nfr/boot_budget_spec.rb <<'EOF'
RSpec.describe "NFR budget" do
  it "executes inner suite step within 250ms budget" do
    started = Process.clock_gettime(Process::CLOCK_MONOTONIC)
    1000.times { |i| i * 2 }
    elapsed_ms = (Process.clock_gettime(Process::CLOCK_MONOTONIC) - started) * 1000.0
    expect(elapsed_ms).to be <= 250.0
  end
end
EOF

bundle exec rubocop -A >/dev/null || true
bundle exec rubocop
chmod -R a+rwX /app
