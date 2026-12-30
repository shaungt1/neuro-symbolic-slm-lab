"""HTTP controllers, one file per area. They check a request and call the modules that do the work."""

from . import experiments, library, models, settings, work

ROUTERS = (experiments.router, models.router, work.router, library.router, settings.router)
