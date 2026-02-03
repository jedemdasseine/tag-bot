# -*- coding: utf-8 -*-
"""Middleware для принудительной кодировки UTF-8 в ответах — кириллица без кракозябр."""


class ForceUTF8CharsetMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        content_type = response.get("Content-Type", "")
        if "text/html" in content_type and "charset=" not in content_type:
            response["Content-Type"] = "text/html; charset=utf-8"
        elif "text/html" in content_type and "charset=utf-8" not in content_type.lower():
            response["Content-Type"] = content_type.split(";")[0].strip() + "; charset=utf-8"
        return response
