rule all:
    input:
        "data/observations.csv",
        "data/inventory.json",
        "results/predictions.csv",
        "results/metrics.csv",
        "results/pooled.csv",
        "results/annual.csv",
        "results/coefficients.csv",
        "results/spectrum.csv",
        "results/cycle.csv",
        "results/grid_sensitivity.csv",
        "results/summary.json",
        "results/domain_summary.json",
        "results/figures/record.pdf",
        "results/figures/diagnostics.pdf",
        "results/figures/forecast.pdf"

rule prepare:
    input:
        "data/raw/archive.csv",
        "src/prepare.py"
    output:
        "data/observations.csv",
        "data/inventory.json"
    shell:
        "python src/prepare.py"

rule analyze:
    input:
        "data/observations.csv",
        "src/models.py",
        "src/analysis.py"
    output:
        "results/predictions.csv",
        "results/metrics.csv",
        "results/pooled.csv",
        "results/annual.csv",
        "results/coefficients.csv",
        "results/spectrum.csv",
        "results/cycle.csv",
        "results/grid_sensitivity.csv",
        "results/summary.json"
    shell:
        "python src/analysis.py"

rule figures:
    input:
        "data/observations.csv",
        "results/coefficients.csv",
        "results/spectrum.csv",
        "results/cycle.csv",
        "results/predictions.csv",
        "results/metrics.csv",
        "src/figures.py"
    output:
        "results/figures/record.pdf",
        "results/figures/diagnostics.pdf",
        "results/figures/forecast.pdf"
    shell:
        "python src/figures.py"

rule domain_checks:
    input:
        "data/observations.csv",
        "src/models.py",
        "src/domain_checks.py"
    output:
        "results/domain_summary.json"
    shell:
        "python src/domain_checks.py"

