from flask import Blueprint

file_bp = Blueprint("file_bp", __name__, url_prefix="/api/storage")

from file_api import files  # noqa: E402, F401
from file_api import helpers  # noqa: E402, F401
from file_api import stats  # noqa: E402, F401
from file_api import upload  # noqa: E402, F401
from file_api import versions  # noqa: E402, F401
