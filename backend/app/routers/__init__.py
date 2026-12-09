"""Generated routers: one per architecture component that owns endpoints.

Every endpoint that only a signed-in clinician may call is built on `protected_router`,
so the shared auth dependency (`app.auth.current_user`) sits on the router itself
(AC-068, NFR-007): a handler that forgets `Depends(current_user)` is still rejected
when the caller is not authenticated, because the router never lets the request reach
it without one.
"""

from fastapi import APIRouter, Depends

from app.auth import current_user


def protected_router(*, prefix: str, tags: list[str]) -> APIRouter:
    """An `APIRouter` every route of which requires a signed-in clinician.

    Build every router that owns a protected clinician endpoint with this, instead of
    `APIRouter(...)` directly, so the whole router is authenticated consistently.
    """
    return APIRouter(prefix=prefix, tags=tags, dependencies=[Depends(current_user)])
