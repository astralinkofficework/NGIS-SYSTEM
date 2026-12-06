"""Local test boundary: no external HTTP, WebSockets, beacons or telemetry.

This changes test responses only. Production page permissions/CSP are untouched.
"""
from urllib.parse import urlsplit

CSP="connect-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self'; frame-src 'self' blob:; object-src 'none'"

def external(url,base):
 target=urlsplit(url);origin=urlsplit(base)
 return target.scheme in ('http','https','ws','wss') and (target.scheme,target.netloc)!=(origin.scheme,origin.netloc)

def handle_local_route(route,base,blocked):
 request=route.request
 if external(request.url,base):
  target=urlsplit(request.url);blocked.add(target.scheme+'://'+target.netloc+target.path)
  return route.abort('blockedbyclient')
 if urlsplit(request.url).path.startswith('/api/') and request.method not in ('GET','HEAD','OPTIONS'):
  return route.fulfill(status=409,json={'error':{'message':'Read-only verification: no changes submitted.'}})
 if request.resource_type=='document':
  response=route.fetch(max_redirects=0)
  headers=dict(response.headers);headers['content-security-policy']=CSP
  return route.fulfill(response=response,headers=headers)
 return route.continue_()

def install_local_only(context,base,blocked):
 context.route('**/*',lambda route:handle_local_route(route,base,blocked))
 # No workflow under test uses sockets. Block them before page initialization.
 context.route_web_socket('**/*',lambda socket:socket.close())
