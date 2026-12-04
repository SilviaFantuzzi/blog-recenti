const WP = "https://moonlitarchive.wordpress.com/wp-content/uploads/2026/11";

export const CATEGORIES = [
  { slug: "books", path: "/books", name: "Books", tagline: "read, explore, enjoy", image: "https://customer-assets-agu9un31.emergentagent.net/job_homepage-covers--7z4fu0cg/artifacts/566ab7df8d8176c0_libri.png",
    intro: "Stories that live beyond the pages: reviews, reflections and the books that stayed with me." },
  { slug: "cinema", path: "/cinema", name: "Cinema", tagline: "watch, feel, remember", image: "https://customer-assets-agu9un31.emergentagent.net/job_homepage-covers--7z4fu0cg/artifacts/ef2aac591934139e_cinema.png",
    intro: "Films, scenes and the emotions that linger long after the final frame." },
  { slug: "writing", path: "/the-writing-room", name: "The Writing Room", tagline: "write, dream, create", image: "https://customer-assets-agu9un31.emergentagent.net/job_homepage-covers--7z4fu0cg/artifacts/166a0b0c7d46ce32_scrittura.png", short: "Writing Room",
    intro: "Fragments, notes and little stories written in quiet moments." },
  { slug: "mind", path: "/mind", name: "Thoughts & Psychology", tagline: "think, wonder, understand", image: "https://customer-assets-agu9un31.emergentagent.net/job_homepage-covers--7z4fu0cg/artifacts/30f697d44dfc71d9_psicologia.png",
    intro: "Exploring the human mind: how we think, feel, behave and connect." },
  { slug: "science", path: "/scientific-curiosities", name: "Scientific Curiosities", short: "Science", tagline: "discover, question, wonder",
    image: "https://static.prod-images.emergentagent.com/jobs/7d81fde7-0dfd-40b1-8321-33d30b1b8cf9/images/8163c2efdef3dab97b8fe873af2d22969736dd67c4d4ae397d5ccdddc7252bc7.jpeg",
    intro: "Stars, atoms, strange phenomena and the little marvels of science that make the universe feel a bit more magical." },
  { slug: "travel", path: "/travel-journal", name: "Travel Journal", short: "Travel", tagline: "places & memories", image: "https://customer-assets-agu9un31.emergentagent.net/job_homepage-covers--7z4fu0cg/artifacts/18a5a29ba13ba031_viaggi.png",
    intro: "Journeys, cities and quiet corners of the world, collected like postcards in a little travel diary." },
  { slug: "misc", path: "/the-miscellany", name: "The Miscellany", short: "Miscellany", tagline: "music, photos & more", image: "https://customer-assets-agu9un31.emergentagent.net/job_homepage-covers--7z4fu0cg/artifacts/89977f58b81e4136_misto.png",
    intro: "Random thoughts, little discoveries, photographs and everything that doesn't fit anywhere else." },
];

export const catBySlug = (slug) => CATEGORIES.find((c) => c.slug === slug);

export const IMAGES = {
  sleeping: "https://customer-assets-4nw71qhi.emergentagent.net/job_0a202afe-15ab-440a-bffa-2b0936d6b296/artifacts/0ce4a3c52e9e871e_Incollato%2016-11-2026%20alle%2021%3A41%3A31.png",
  looking: "https://customer-assets-4nw71qhi.emergentagent.net/job_0a202afe-15ab-440a-bffa-2b0936d6b296/artifacts/425cd969be1333e7_Incollato%2016-11-2026%20alle%2021%3A41%3A01.png",
  hero: "https://static.prod-images.emergentagent.com/jobs/7d81fde7-0dfd-40b1-8321-33d30b1b8cf9/images/b211c1cf71258dfd8d8b480f0c8dff34cb99588d0ecf889fcf7e39821fe8ab41.jpeg",
};

export const formatDate = (iso) =>
  new Date(iso).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

export const toHtml = (text) =>
  /<[a-z][\s\S]*>/i.test(text)
    ? text
    : text.split(/\n\s*\n/).map((p) => `<p>${p.trim().replace(/\n/g, "<br/>")}</p>`).join("");

export const INSTAGRAM_URL = "https://www.instagram.com/silanarcheth/";
