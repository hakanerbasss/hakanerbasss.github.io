// cv.wizaicorp.com -> GitHub Pages (hakanerbasss.github.io) ters vekil.
// Sunucuya BAĞLI DEĞİL: Cloudflare Worker olarak çalışır (ücretsiz plan: günde 100 bin istek).
// Adres çubuğunda cv.wizaicorp.com kalır; içerik doğrudan GitHub Pages'ten gelir.
// GitHub Pages'e özel alan adı BAĞLANMAZ (tüm github.io adresleri, app-ads.txt, gizlilik sayfaları olduğu gibi kalır).
// Kurulum: deploy/cloudflare/README.md
const ORIGIN = "hakanerbasss.github.io";

export default {
  async fetch(request) {
    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response("Method Not Allowed", { status: 405, headers: { Allow: "GET, HEAD" } });
    }
    const url = new URL(request.url);
    if (url.pathname === "/") return Response.redirect(`${url.origin}/cv/`, 302);

    const target = new URL(request.url);
    target.protocol = "https:";
    target.hostname = ORIGIN;
    target.port = "";

    const res = await fetch(target.toString(), {
      method: request.method,
      headers: request.headers,
      redirect: "manual",            // GitHub'ın /cv -> /cv/ yönlendirmesini kendimiz çevireceğiz
    });
    const out = new Response(res.body, res);
    const loc = out.headers.get("Location");
    if (loc) out.headers.set("Location", loc.replace(`https://${ORIGIN}`, url.origin));
    return out;
  },
};
