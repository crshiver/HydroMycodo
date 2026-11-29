from . import config
from .app import app, init_db, start_backgrounds


def main():
    init_db()
    start_backgrounds()
    app.run(host=config.HOST, port=config.PORT)


if __name__ == "__main__":
    main()
