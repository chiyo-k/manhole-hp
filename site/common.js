// 全ページ共通の上の帯（メニュー）と下の帯。ページの <div id="site-header"> と <div id="site-footer"> に入れる。
// ファイルをダブルクリックで開いても動くように、読みこみ（fetch）は使わない。
"use strict";
// ★ ここだけ書きかえれば、全ページに反映される（Instagram・YouTube のアドレス）
window.SITE_LINKS = {
  instagram: "",        // 例：https://www.instagram.com/○○○/（和也さんに確認中）
  youtubeVideo: "",     // イメージ動画の YouTube のアドレス（できたら入れる）
  youtubeChannel: "",   // YouTube のチャンネルのアドレス（あれば）
};
(function () {
  const MENU = [
    ["index.html", "ホーム"],
    ["products.html", "製品紹介"],
    ["catalog.html", "カタログ"],
    ["estimate.html", "概算見積もり"],
    ["company.html", "会社案内"],
    ["access.html", "アクセス"],
    ["qa.html", "よくある質問"],
    ["contact.html", "お問い合わせ"],
  ];
  const L = window.SITE_LINKS;
  const EXTRA = [["digital/index.html", "デジタルカタログ"], ["drawings.html", "製品図面"], ["documents.html", "納入仕様書・完成図"],
    ["news.html", "お知らせ"], ["cases.html", "施工事例"], ["movies.html", "動画"], ["sitemap.html", "サイトマップ"], ["privacy.html", "プライバシーポリシー"]];
  const IG_ICON = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2"/><circle cx="17.5" cy="6.5" r="1.3" fill="currentColor"/></svg>';
  const B = window.SITE_BASE || ""; // products/ などの下のページでは "../"
  const here = B ? "products.html" : (location.pathname.split("/").pop() || "index.html");
  const nav = MENU.map(([href, label]) =>
    `<a href="${B}${href}"${href === here ? ' class="active"' : ""}${href === "estimate.html" ? ' data-em="1"' : ""}>${label}</a>`).join("");

  const header = `
  <div class="sample-band">見本です（公開前）。写真はあとで入れます。</div>
  <header class="site-header">
    <div class="inner">
      <a class="brand" href="${B}index.html">
        <span class="mark">MH</span>
        <span><span class="name">株式会社マンホール商会</span><span class="tag">ハンドホール作りのプロフェッショナル</span></span>
      </a>
      <a class="sns-ig" href="${L.instagram || "#"}" target="_blank" rel="noopener" title="Instagram" ${L.instagram ? "" : 'onclick="alert(\'Instagram のアドレスは確認中です\');return false;"'}>${IG_ICON}</a>
      <div class="head-contact">
        <span class="tel">TEL 03-3313-8231</span><span class="hours">受付時間（確認中）</span>
      </div>
      <button class="menu-btn" aria-label="メニュー" onclick="document.body.classList.toggle('menu-open')">☰</button>
    </div>
    <nav class="site-nav"><div class="inner">${nav}</div></nav>
  </header>`;

  const footer = `
  <section class="cta">
    <div class="inner">
      <div>
        <h2>登録済みのお客様は、24時間いつでも概算見積もり</h2>
        <p>製品・数量・穴加工を選ぶだけで、概算見積書（PDF）がすぐにできます。</p>
      </div>
      <a class="btn btn-em" href="${B}estimate.html">概算見積もりへ</a>
    </div>
  </section>
  <footer class="site-footer">
    <div class="inner">
      <div>
        <div class="f-name">株式会社マンホール商会</div>
        <p>本社・営業部　〒168-0062 東京都杉並区方南2-8-2<br>TEL 03-3313-8231　FAX 03-3313-8232</p>
        <p><a class="f-sns" href="${L.instagram || "#"}" target="_blank" rel="noopener">${IG_ICON} Instagram</a>　<a class="f-sns" href="${L.youtubeChannel || "#"}" target="_blank" rel="noopener">▶ YouTube</a></p>
      </div>
      <div class="f-links">${MENU.map(([h, l]) => `<a href="${B}${h}">${l}</a>`).join("")}${EXTRA.map(([h, l]) => `<a href="${B}${h}">${l}</a>`).join("")}</div>
    </div>
    <div class="copy">© 2026 株式会社マンホール商会</div>
  </footer>`;

  document.getElementById("site-header").outerHTML = header;
  document.getElementById("site-footer").outerHTML = footer;
})();
