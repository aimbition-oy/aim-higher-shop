from hypothesis import HealthCheck, settings

settings.register_profile("same", derandomize=True, max_examples=200, deadline=None, suppress_health_check=[HealthCheck.too_slow])   # same commit, same verdict
settings.load_profile("same")
