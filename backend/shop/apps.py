from django.apps import AppConfig


class ShopConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "shop"

    def ready(self):
        # Неудачные и удачные входы (в том числе в админку) считает защита входа
        from django.contrib.auth.signals import user_logged_in, user_login_failed

        from . import security

        user_login_failed.connect(security.on_login_failed, dispatch_uid="shop-login-failed")
        user_logged_in.connect(security.on_login_success, dispatch_uid="shop-login-success")
