// Unsplash 키를 브라우저에 드러내지 않으려고 서버에서 대신 부른다.
// GET /api/photos?q=검색어     사진 후보
// GET /api/photos?used=사진id  사진을 썼다고 Unsplash에 알림 (API 약관)
module.exports = async (req, res) => {
  const send = (status, body, cache = "no-store") => {
    res.statusCode = status;
    res.setHeader("Content-Type", "application/json; charset=utf-8");
    res.setHeader("Cache-Control", cache);
    res.end(JSON.stringify(body));
  };
  const params = new URL(req.url, "http://localhost").searchParams;
  const q = (params.get("q") || "").trim();
  const used = params.get("used") || "";
  const key = (process.env.UNSPLASH_ACCESS_KEY || "").trim();

  if (!/^[\w-]{5,20}$/.test(used) && (!q || q.length > 40)) return send(400, { error: "검색어를 1~40자로 적어 주세요." });
  if (!key) return send(503, { error: "사진 키가 아직 연결되지 않았어요. Vercel에 UNSPLASH_ACCESS_KEY를 넣어 주세요." });

  const path = used ? `/photos/${used}/download`
    : `/search/photos?${new URLSearchParams({ query: q, per_page: 12, content_filter: "high" })}`;
  try {
    const r = await fetch(`https://api.unsplash.com${path}`, {
      headers: { Authorization: `Client-ID ${key}`, "Accept-Version": "v1" },
      signal: AbortSignal.timeout(8000),
    });
    // Unsplash는 시간당 한도를 넘기면 403을 준다
    if (r.status === 403 || r.status === 429) return send(429, { error: "이번 시간에 쓸 수 있는 사진 검색을 다 썼어요. 한 시간 뒤에 다시 해 주세요." });
    if (!r.ok) return send(502, { error: "사진을 가져오지 못했어요. 잠시 뒤에 다시 해 주세요." });
    if (used) return send(200, { ok: true });
    const { results } = await r.json();
    send(200, results.map((p) => ({ id: p.id, url: p.urls.raw, name: p.user.name, link: p.user.links.html })),
      "s-maxage=86400"); // 같은 검색어는 하루 동안 저장해 한도를 아낀다
  } catch {
    send(502, { error: "사진을 가져오지 못했어요. 잠시 뒤에 다시 해 주세요." });
  }
};
