"""HTTP controllers, one file per area. They check a request and call the modules that do the work."""

from . import (
           bulk,
           catalogue,
           chats,
           experiments,
           guides,
           library,
           models,
           settings,
           work,
)

ROUTERS = (experiments.router, models.router, work.router, bulk.router, library.router, catalogue.router,
           settings.router, guides.router, chats.router)
