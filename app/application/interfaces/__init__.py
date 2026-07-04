"""Application-owned ports (interfaces).

These are the boundaries that adapters implement. The use-case layer imports
these protocols, never concrete SQLAlchemy, OpenAI, JWT, or passlib classes.
"""
