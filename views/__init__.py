from .notification_view import notification_router
from .ontology_indexing_view import ontology_indexing_router
from .project_view import project_router
from .user_view import users_router
from .vote_view import term_router, term_vote_router, vote_router

routers = [
    notification_router,
    ontology_indexing_router,
    project_router,
    users_router,
    term_router,
    vote_router,
    term_vote_router,
]
