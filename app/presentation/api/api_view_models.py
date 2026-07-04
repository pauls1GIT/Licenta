"""
api_view_models.py — REMOVED
==============================
All response models have been replaced by typed output contracts in the
application layer:

    app/application/contracts/

The output contracts are plain frozen dataclasses (no framework dependency).
FastAPI serialises them natively; use them directly as ``response_model=``
where OpenAPI documentation is desired.

Examples:

    from app.application.contracts.authentication_contracts import TokenOutput
    from app.application.contracts.practice_contracts import ChallengeOutput
    from app.application.contracts.battle_contracts import LobbyOutput, JoinLobbyOutput
    from app.application.contracts.profile_contracts import ProfileOutput
    # … etc.
"""

# If any old import still references this module it will get an ImportError
# with the message above rather than a silent AttributeError.
raise ImportError(
    "api_view_models has been removed. "
    "Import response types from app.application.contracts instead."
)
