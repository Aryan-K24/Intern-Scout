import os
import sys
import json

# Add project root to sys.path
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app import app

# WSGI Middleware to inspect and normalize PATH_INFO for Vercel
class VercelPathMiddleware:
    def __init__(self, wsgi_app):
        self.wsgi_app = wsgi_app

    def __call__(self, environ, start_response):
        # Quick debug hook
        raw_path = environ.get('PATH_INFO', '')
        x_matched = environ.get('HTTP_X_MATCHED_PATH', '')
        x_forwarded = environ.get('HTTP_X_FORWARDED_URI', '')
        
        # Check if caller wants to inspect environ
        if 'debug' in raw_path or 'debug' in x_matched:
            data = {k: str(v) for k, v in environ.items() if not k.startswith('wsgi.')}
            body = json.dumps(data, indent=2).encode('utf-8')
            start_response('200 OK', [
                ('Content-Type', 'application/json'),
                ('Content-Length', str(len(body)))
            ])
            return [body]

        # Use original requested path if available from Vercel headers
        orig = x_matched or x_forwarded
        if orig:
            # strip query if any
            clean_orig = orig.split('?')[0]
            if clean_orig:
                environ['PATH_INFO'] = clean_orig
        else:
            for prefix in ('/api/index.py', '/api/index'):
                if raw_path == prefix:
                    environ['PATH_INFO'] = '/'
                    break
                elif raw_path.startswith(prefix + '/'):
                    environ['PATH_INFO'] = raw_path[len(prefix):]
                    break

        return self.wsgi_app(environ, start_response)

app.wsgi_app = VercelPathMiddleware(app.wsgi_app)
