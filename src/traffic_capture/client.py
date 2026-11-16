"""Authenticated API-only transport with finite timeouts and bounded caller retries."""
import httpx
from urllib.parse import urlsplit


class SubmissionError(Exception):
    def __init__(self, status):
        self.transient = status in (0, 429, 502, 503, 504)
        super().__init__('monitoring_request_failed_'+str(status))


class ApiClient:
    def __init__(self, base, username=None, password=None, token=None):
        target=urlsplit(base)
        if target.username or target.password or target.query or target.fragment or target.path not in ('','/') or not target.hostname:
            raise ValueError('Use a plain API origin without userinfo, path, query or fragment')
        if target.scheme!='https' and not (target.scheme=='http' and target.hostname in ('127.0.0.1','localhost','backend')):
            raise ValueError('Use a local API or HTTPS for a remote worker')
        self.client = httpx.Client(base_url=base.rstrip('/'), timeout=5, trust_env=False)
        self.username, self.password = username, password
        if token:
            self.client.headers['Authorization'] = 'Bearer '+token
        else:
            self.login()

    def login(self):
        response = self.client.post('/api/auth/login', json={'username': self.username, 'password': self.password})
        if response.status_code != 200:
            raise SubmissionError(response.status_code)
        self.client.headers['Authorization'] = 'Bearer '+response.json()['access_token']

    def request(self, method, path, **kwargs):
        try:
            response = self.client.request(method, path, **kwargs)
            if response.status_code == 401 and self.password:
                self.login()
                response = self.client.request(method, path, **kwargs)
            if response.is_error:
                raise SubmissionError(response.status_code)
            return response.json()
        except httpx.HTTPError:
            raise SubmissionError(0) from None

    def send_flows(self, identifier, rows):
        return self.request('POST', f'/api/monitoring/sessions/{identifier}/flows', json={'records': rows})

    def progress(self, identifier, statistics, status='running', error_code=None):
        return self.request('POST', f'/api/monitoring/sessions/{identifier}/progress',
                            json={'statistics': {k: v for k, v in statistics.items() if k != 'error_codes'}, 'status': status, 'error_code': error_code})

    def close(self):
        if self.password:
            try:
                self.client.post('/api/auth/logout', timeout=1)
            except httpx.HTTPError:
                pass
        self.client.close()
