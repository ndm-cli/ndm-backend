![Heading](assets/titel.png)

![Python](https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54)
![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=green)
![DjangoREST](https://img.shields.io/badge/django%20rest-ff1709?style=for-the-badge&logo=django&logoColor=white)
![Postgres](https://img.shields.io/badge/postgres-%23316192.svg?style=for-the-badge&logo=postgresql&logoColor=white)
![PyPi](https://img.shields.io/badge/pypi-%23ececec.svg?style=for-the-badge&logo=pypi&logoColor=1f73b7)
![Gunicorn](https://img.shields.io/badge/gunicorn-%298729.svg?style=for-the-badge&logo=gunicorn&logoColor=white)
![UV](https://img.shields.io/badge/-UV-%23000000?style=for-the-badge&logo=uv)

![NDM](https://custom-icon-badges.demolab.com/badge/Node_Dependency_Monitor-NDM?style=for-the-badge&logo=ndm&label=NDM&labelColor=white&color=gray)

Status:  
Early development
The API is not stable yet.
Breaking changes may occur.

The CLI communicates with this backend via a REST API to analyze packages in isolated sandboxes.

---

# About

ndm-backend is the server component of ndm.

It provides:
- package analysis
- sandbox execution
- analysis caching
- REST API for the CLI

---

# Contents
- [Installation](#installation)
- [Documentation](docs/README.md)
- [Contribution](CONTRIBUTING.md)
- [Website](#website)
- [License](#license)
- [The Team](#the-team)

---

# Website
coming soon...

---

# License
This project is published under the Apache 2.0 License.  
[More information](LICENSE)

---

# Installation
clone the repository
```bash
git clone git@github.com:ndm-cli/ndm-backend.git
```
## Install UV
Windows:
```bash
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
Linux and MacOS:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Install dependencies and create virtual environment

```bash
uv sync
```

## Environment variables
Create a .env file in the root directory and add the following variables
```
SECRET_KEY=your-secret-key
DEBUG=True

POSTGRES_DB=your-database-name
POSTGRES_USER=your-username
POSTGRES_PASSWORD=your-password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

ALLOWED_HOSTS=localhost

CSRF_TRUSTED_ORIGINS=http://localhost:3000
```

## Migrations
Run the following command to apply the migrations
```bash
uv run manage.py migrate
```

## Run the server
Finally, run the server
```bash
uv run manage.py runserver
```

---

# The Team
| name         | role        | github                                           |
|--------------|-------------|--------------------------------------------------|
| entenute     | main dev    | [@entenute](https://github.com/entenute)         |
| KArtoffelUTE | backend dev | [@KArtoffelUTE](https://github.com/KArtoffelUTE) |
