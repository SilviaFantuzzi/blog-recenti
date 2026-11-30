import AboutContent from "@/components/AboutContent";
import SubscribeBox from "@/components/SubscribeBox";
import { IMAGES } from "@/constants/site";

export default function AboutPage() {
  return (
    <main className="wrap narrow section fade-up" data-testid="about-page-container">
      <img src={IMAGES.sleeping} alt="" className="sleeping-img center-block" />
      <AboutContent />
      <SubscribeBox />
    </main>
  );
}
