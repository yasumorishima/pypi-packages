# PyPI Packages

My published Python packages on PyPI.

## MLB / Baseball

| Package | Description | PyPI | GitHub | Version |
|---|---|---|---|---|
| [savant-extras](https://pypi.org/project/savant-extras/) | MLB Statcast bat tracking data fetcher | [PyPI](https://pypi.org/project/savant-extras/) | [GitHub](https://github.com/yasumorishima/savant-extras) | [![PyPI version](https://img.shields.io/pypi/v/savant-extras)](https://pypi.org/project/savant-extras/) |
| [baseball-field-viz](https://pypi.org/project/baseball-field-viz/) | Matplotlib baseball field drawing, Statcast spray chart, and pitch zone chart | [PyPI](https://pypi.org/project/baseball-field-viz/) | [GitHub](https://github.com/yasumorishima/baseball-field-viz) | [![PyPI version](https://img.shields.io/pypi/v/baseball-field-viz)](https://pypi.org/project/baseball-field-viz/) |

## Kaggle

| Package | Description | PyPI | GitHub | Version |
|---|---|---|---|---|
| [kaggle-notebook-deploy](https://pypi.org/project/kaggle-notebook-deploy/) | Deploy Kaggle Notebooks via git push | [PyPI](https://pypi.org/project/kaggle-notebook-deploy/) | [GitHub](https://github.com/yasumorishima/kaggle-notebook-deploy) | [![PyPI version](https://img.shields.io/pypi/v/kaggle-notebook-deploy)](https://pypi.org/project/kaggle-notebook-deploy/) |
| [kaggle-wandb-sync](https://pypi.org/project/kaggle-wandb-sync/) | Sync W&B offline runs from Kaggle Notebooks | [PyPI](https://pypi.org/project/kaggle-wandb-sync/) | [GitHub](https://github.com/yasumorishima/kaggle-wandb-sync) | [![PyPI version](https://img.shields.io/pypi/v/kaggle-wandb-sync)](https://pypi.org/project/kaggle-wandb-sync/) |

## SIGNATE

| Package | Description | PyPI | GitHub | Version |
|---|---|---|---|---|
| [signate-deploy](https://pypi.org/project/signate-deploy/) | Automate SIGNATE competition setup and submission via GitHub Actions | [PyPI](https://pypi.org/project/signate-deploy/) | [GitHub](https://github.com/yasumorishima/signate-deploy) | [![PyPI version](https://img.shields.io/pypi/v/signate-deploy)](https://pypi.org/project/signate-deploy/) |
| [signate-wandb-sync](https://pypi.org/project/signate-wandb-sync/) | Record SIGNATE competition scores to W&B | [PyPI](https://pypi.org/project/signate-wandb-sync/) | [GitHub](https://github.com/yasumorishima/signate-wandb-sync) | [![PyPI version](https://img.shields.io/pypi/v/signate-wandb-sync)](https://pypi.org/project/signate-wandb-sync/) |

## Weekly check

Every Monday, [CLI check](.github/workflows/cli-check.yml) installs kaggle-notebook-deploy, kaggle-wandb-sync and signate-deploy from PyPI and runs them with the newest `kaggle` and `signate` commands. Only the network is replaced. It notices a renamed option in either command, and a changed output format in `kaggle`. It never logs in or submits. A failure opens an issue here, and the next pass closes it.
