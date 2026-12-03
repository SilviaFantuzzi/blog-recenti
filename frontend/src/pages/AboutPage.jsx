import AboutContent from "@/components/AboutContent";
import SubscribeBox from "@/components/SubscribeBox";

export default function AboutPage() {
  return (
    <main className="wrap narrow section fade-up" data-testid="about-page-container">
      <AboutContent />
      <SubscribeBox />
    </main>
  );
}
