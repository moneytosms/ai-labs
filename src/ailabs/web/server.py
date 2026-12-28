"""The web app. See "Web app" in Spec.md."""

from fastapi import FastAPI

from ailabs.course import Course


def create_app(course: Course) -> FastAPI:
    """Build the app. Settings and the workspace are read per request, so setup needs no restart."""
    raise NotImplementedError


def serve(course: Course, port: int = 4242, open_browser: bool = True) -> int:
    """Pull, start Autosave, run uvicorn on 127.0.0.1 until Ctrl+C, then stop Autosave (pushes).

    Returns an exit code. Prints one clear line if the port is taken.
    """
    raise NotImplementedError
