"""Local development entry point."""

import os

from dotenv import load_dotenv

load_dotenv()

from sax_practice import create_app


app = create_app(os.environ.get("SAX_ENV", "development"))


if __name__ == "__main__":
    app.run(port=int(os.environ.get("SAX_PORT", "5052")), use_reloader=False)
