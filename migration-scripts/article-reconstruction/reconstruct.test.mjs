import { describe, it, expect } from "vitest";
import { fileURLToPath } from "node:url";
import { dirname } from "node:path";
import { reconstruct, buildPhotoUrls, extractEmbeddedMedia, DATA_DIR } from "./reconstruct.js";

const DIR = DATA_DIR;

// ---------------------------------------------------------------------------
// buildPhotoUrls
// ---------------------------------------------------------------------------
describe("buildPhotoUrls", () => {
  it("retourne null si aucune photo", () => {
    expect(buildPhotoUrls({})).toBeNull();
  });

  it("ignore les valeurs 'none'", () => {
    expect(buildPhotoUrls({ photo: "none" })).toBeNull();
  });

  it("retourne les URLs présentes", () => {
    const p = {
      photo: "https://example.com/grande.jpg",
      photo_default: "https://example.com/default.jpg",
      photo_old_path: "none",
    };
    const result = buildPhotoUrls(p);
    expect(result).toEqual({
      photo: "https://example.com/grande.jpg",
      photo_default: "https://example.com/default.jpg",
    });
  });

  it("ne retourne que les clés reconnues", () => {
    const p = { photo: "https://example.com/img.jpg", custom_key: "ignored" };
    const result = buildPhotoUrls(p);
    expect(result).not.toHaveProperty("custom_key");
  });
});

// ---------------------------------------------------------------------------
// extractEmbeddedMedia
// ---------------------------------------------------------------------------
describe("extractEmbeddedMedia", () => {
  it("retourne null si item est null", () => {
    expect(extractEmbeddedMedia(null)).toBeNull();
  });

  it("retourne null si aucun iframe", () => {
    expect(extractEmbeddedMedia({ "content:encoded": { __cdata: "<p>texte</p>" } })).toBeNull();
  });

  it("extrait une iframe YouTube", () => {
    const item = {
      "content:encoded": {
        __cdata: `<iframe src="https://www.youtube.com/embed/abc123" width="560"></iframe>`,
      },
    };
    const result = extractEmbeddedMedia(item);
    expect(result).toHaveLength(1);
    expect(result[0]).toEqual({ type: "iframe", url: "https://www.youtube.com/embed/abc123" });
  });

  it("extrait plusieurs iframes", () => {
    const item = {
      "content:encoded": {
        __cdata: `
          <iframe src="https://www.youtube.com/embed/aaa"></iframe>
          <iframe src="https://www.youtube.com/embed/bbb"></iframe>
        `,
      },
    };
    expect(extractEmbeddedMedia(item)).toHaveLength(2);
  });
});

// ---------------------------------------------------------------------------
// reconstruct — test d'intégration
// ---------------------------------------------------------------------------
describe("reconstruct", () => {
  const article = reconstruct(DIR, "59091081");

  it("produit un objet avec l'id correct", () => {
    expect(article.id).toBe("59091081");
  });

  it("a le bon titre", () => {
    expect(article.title).toBe("Les mille vies de Melvin");
  });

  it("a le bon auteur", () => {
    expect(article.author).toBe("Julien Legros");
  });

  it("a le statut publish (depuis le XML)", () => {
    expect(article.status).toBe("publish");
  });

  it("a la catégorie INTERVIEWS (depuis le XML)", () => {
    expect(article.category).toContain("INTERVIEWS");
  });

  it("contient tous les tags attendus", () => {
    expect(article.tags).toContain("Melvin Van Peebles");
    expect(article.tags).toContain("blaxploitation");
    expect(article.tags).toContain("Earth Wind and Fire");
  });

  it("n'a pas de tags en doublon", () => {
    expect(article.tags.length).toBe(new Set(article.tags).size);
  });

  it("a 7 paragraphes dans l'ordre", () => {
    expect(article.paragraphs).toHaveLength(7);
    const positions = article.paragraphs.map((p) => p.position);
    expect(positions).toEqual([1, 2, 3, 4, 5, 6, 7]);
  });

  it("le premier paragraphe a du texte HTML et une photo", () => {
    const p1 = article.paragraphs[0];
    expect(p1.text_html).toContain("Melvin Van Peebles");
    expect(p1.photos).toHaveProperty("photo_grande");
  });

  it("les paragraphes de type liste ont un subheading", () => {
    const withSubheading = article.paragraphs.filter((p) => p.subheading);
    expect(withSubheading.length).toBeGreaterThanOrEqual(3);
  });

  it("contient une vidéo YouTube embarquée", () => {
    expect(article.embedded_media).toHaveLength(1);
    expect(article.embedded_media[0].url).toContain("youtube.com/embed");
  });

  it("a les _sources renseignées", () => {
    expect(article._sources).toHaveProperty("post_get");
    expect(article._sources).toHaveProperty("xml_backup");
  });

  it("n'a pas de clés null au premier niveau", () => {
    for (const [k, v] of Object.entries(article)) {
      expect(v, `la clé "${k}" ne devrait pas être null`).not.toBeNull();
    }
  });
});
