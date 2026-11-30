import os
import sys
import urllib.parse

# Add project root to sys.path
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app import app

# WSGI Middleware to normalize PATH_INFO for Vercel serverless rewrites
class VercelPathMiddleware:
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        raw_path = environ.get('PATH_INFO', '')
        query_string = environ.get('QUERY_STRING', '')

        # 1. Check if route was forwarded via query parameter __route
        parsed_qs = urllib.parse.parse_qs(query_string, keep_blank_values=True)
        if '__route' in parsed_qs:
            route = parsed_qs.pop('__route')[0]
            environ['PATH_INFO'] = route if route.startswith('/') else '/' + route
            environ['QUERY_STRING'] = urllib.parse.urlencode([(k, v) for k, vs in parsed_qs.items() for v in vs])
            return self.wsgi_app(environ, start_response)

        # 2. Check if route was forwarded via path rewrite /api/index/...
        for prefix in ('/api/index.py', '/api/index'):
            if raw_path == prefix or raw_path == prefix + '/':
                environ['PATH_INFO'] = '/'
                break
            elif raw_path.startswith(prefix + '/'):
                clean_path = raw_path[len(prefix):]
                environ['PATH_INFO'] = clean_path if clean_path.startswith('/') else '/' + clean_path
                break

        return self.wsgi_app(environ, start_response)

app.wsgi_app = VercelPathMiddleware(app.wsgi_app)
