// Switches and content for features that are built but not yet live.

export const FEATURES = {
  // Affiliate block on the page. Stays false until the freelance permit, the own domain and the
  // affiliate approvals are in place. Add ?preview=affiliates to the address to see the layout.
  affiliates: false,
  // Where the page gets its forecast:
  //   "live" = asks Open-Meteo from the phone (today, non-commercial)
  //   "file" = reads data/latest/<city>.json, prepared each morning by the daily job from the free
  //            sources (Copernicus + MET Norway). Used once the site moves to Cloudflare.
  dataMode: "live",
};

// Experiences suggested under today's verdict. `clear` shows on Clear blue and Blue days, `hazy` on
// Milky and Gray days. `url` stays empty until the affiliate links are approved; items without a
// url are only shown in preview.
export const EXPERIENCES = {
  dubai: {
    clear: [
      { title: "Burj Khalifa: At the Top", note: "Levels 124–125; the view is at its best today", url: "" },
      { title: "Helicopter tour over the skyline", note: "Clear air means sharp photos", url: "" },
      { title: "Yacht or dhow cruise, Dubai Marina", note: "Blue water, blue sky", url: "" },
    ],
    hazy: [
      { title: "Museum of the Future", note: "Indoors, so the haze doesn't matter", url: "" },
      { title: "Dubai Aquarium & Underwater Zoo", note: "A good indoor plan for a gray day", url: "" },
      { title: "Evening desert safari", note: "Haze makes for soft, golden sunsets", url: "" },
    ],
  },
};
