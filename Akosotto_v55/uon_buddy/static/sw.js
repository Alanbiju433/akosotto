/**
 * Akosotto Service Worker
 * Enables PWA install + offline fallback
 */
const CACHE_NAME = 'akosotto-v15';
const OFFLINE_URLS = ['/chat', '/login', '/register'];

// Install — cache key pages
self.addEventListener('install', e => {
  self.skipWaiting();
  e.waitUntil(
    caches.open(CACHE_NAME).then(cache =>
      cache.addAll(OFFLINE_URLS).catch(() => {})
    )
  );
});

// Activate — clean old caches
self.addEventListener('activate', e => {
  e.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE_NAME).map(k => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// Fetch — network-first, fall back to cache for navigations
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET') return;
  const url = new URL(e.request.url);

  // Don't cache API calls
  if (url.pathname.startsWith('/api/')) return;

  e.respondWith(
    fetch(e.request)
      .then(resp => {
        // Cache successful page loads
        if (resp.ok && e.request.mode === 'navigate') {
          const clone = resp.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(e.request, clone));
        }
        return resp;
      })
      .catch(() => {
        // Offline: serve from cache
        return caches.match(e.request).then(cached =>
          cached || caches.match('/chat')
        );
      })
  );
});

// Push notifications
self.addEventListener('push', e => {
  let data = { title: 'Akosotto', body: "Don't forget to check in today! 🔥" };
  try { data = e.data.json(); } catch(_) {}
  e.waitUntil(
    self.registration.showNotification(data.title || 'Akosotto', {
      body:    data.body  || "Your study buddy is waiting!",
      icon:    data.icon  || '/static/icon-192.png',
      badge:   '/static/icon-192.png',
      tag:     data.tag   || 'akosotto-daily',
      data:    { url: data.url || '/chat' },
      vibrate: [200, 100, 200],
    })
  );
});

// Notification click → open the app
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const target = e.notification.data?.url || '/chat';
  e.waitUntil(
    clients.matchAll({ type: 'window' }).then(wins => {
      for (const win of wins) {
        if (win.url.includes(target) && 'focus' in win) return win.focus();
      }
      return clients.openWindow(target);
    })
  );
});
