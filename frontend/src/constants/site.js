const WP = "https://moonlitarchive.wordpress.com/wp-content/uploads/2026/11";

export const CATEGORIES = [
  { slug: "books", path: "/books", name: "Books", tagline: "read, explore, enjoy", image: `${WP}/libri.png`,
    intro: "Stories that live beyond the pages: reviews, reflections and the books that stayed with me." },
  { slug: "cinema", path: "/cinema", name: "Cinema", tagline: "watch, feel, remember", image: `${WP}/cinema.png`,
    intro: "Films, scenes and the emotions that linger long after the final frame." },
  { slug: "writing", path: "/the-writing-room", name: "The Writing Room", tagline: "write, dream, create", image: `${WP}/scrittura.png`,
    intro: "Fragments, notes and little stories written in quiet moments." },
  { slug: "mind", path: "/mind", name: "Thoughts & Psychology", tagline: "think, wonder, understand", image: `${WP}/psicologia.png`,
    intro: "Exploring the human mind: how we think, feel, behave and connect." },
  { slug: "science", path: "/scientific-curiosities", name: "Scientific Curiosities", short: "Science", tagline: "discover, question, wonder",
    image: "https://static.prod-images.emergentagent.com/jobs/7d81fde7-0dfd-40b1-8321-33d30b1b8cf9/images/8163c2efdef3dab97b8fe873af2d22969736dd67c4d4ae397d5ccdddc7252bc7.jpeg",
    intro: "Stars, atoms, strange phenomena and the little marvels of science that make the universe feel a bit more magical." },
];

export const catBySlug = (slug) => CATEGORIES.find((c) => c.slug === slug);

export const IMAGES = {
  sleeping: `${WP}/incollato-16-11-2026-alle-214131.png`,
  hero: `${WP}/02-hero-lillustrazione-della-ragazza-con-il-gatto-il-titolo-welcome-to-moonlit-archive-e-il-pulsante-discover-more.jpeg?w=1600`,
};

export const formatDate = (iso) =>
  new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

export const toHtml = (text) =>
  /<[a-z][\s\S]*>/i.test(text)
    ? text
    : text.split(/\n\s*\n/).map((p) => `<p>${p.trim().replace(/\n/g, "<br/>")}</p>`).join("");
