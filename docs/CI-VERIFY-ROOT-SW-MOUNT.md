# PWA service-worker verification

The existing root StaticFiles mount exposes static/sw.js at /sw.js. The worker's script URL is at the origin root, so its default scope is already /.
