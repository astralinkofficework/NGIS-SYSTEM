import urllib.request

req = urllib.request.urlopen("http://127.0.0.1:3000/assets/css/navbar.css")
content = req.read().decode('utf-8')
print("Length of navbar.css from server:", len(content))
print("Has 'on-hero' in server response?", "on-hero" in content)
print("Index of 'on-hero':", content.find("on-hero"))
