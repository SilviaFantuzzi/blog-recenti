import { IMAGES } from "@/constants/site";
const sections = [
  ["Books & Literature", "I'm fascinated by the worlds hidden between the pages of a book: unforgettable characters, beautiful writing, unexpected perspectives, and stories that stay with us long after we've finished reading. Literature is one of my favourite ways to explore different lives, emotions, and ways of thinking."],
  ["Cinema & Visual Arts", "I love the magic of cinema and its ability to turn images, music, and words into unforgettable experiences. From timeless classics to contemporary discoveries, I'm interested in the stories behind the screen, the emotions they awaken, and the artistic details that make each film unique."],
  ["Psychology & The Human Mind", "One of my greatest curiosities is understanding people: how we think, feel, behave, and connect with one another. Psychology offers endless opportunities to explore the complexity of the human mind, our emotions, relationships, and the little things that make us who we are."],
  ["A Space for Everything I Love", "Moonlit Archive brings all these passions together. It's a place where I can share reviews, reflections, personal discoveries, photographs, travel stories, and random thoughts that deserve a little space of their own."],
];

export default function AboutContent() {
  return (
    <div className="about" data-testid="about-content">
      <img src={IMAGES.looking} alt="Girl with her black cat" className="about-avatar" data-testid="about-avatar" />
      <h2 className="serif-title center">A Little About Me ☾</h2>
      <p className="lead center">The person behind the pages, the photographs, and the endless curiosity.</p>
      <p>Hello, and welcome to my little corner of the world!</p>
      <p>I'm the curious mind behind Moonlit Archive, a space born from my love for art, stories, and everything that makes life a little more fascinating. I've always been drawn to the many ways we can experience and interpret the world. Books, films, photographs, places, and even the quietest moments of everyday life have a special way of revealing something about who we are.</p>
      {sections.map(([t, p]) => (
        <div key={t}>
          <h3 className="about-sub">{t}</h3>
          <p>{p}</p>
        </div>
      ))}
      <p>I don't want this blog to be just a collection of articles. I'd love it to become a small archive of ideas, experiences, and inspirations — a place where art meets everyday life and curiosity never really comes to an end.</p>
      <p>If you share even one of these interests, I hope you'll find something here that speaks to you. Thank you for being part of this little journey.</p>
      <p><em>Stay curious, keep exploring, and never stop collecting stories. ♡</em></p>
    </div>
  );
}
