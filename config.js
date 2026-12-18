// Switches and content for features that are built but not yet live.

export const FEATURES = {
  // Affiliate block on the page. Stays false until the freelance permit, the own domain and the
  // affiliate approvals are in place. Add ?preview=affiliates to the address to see the layout.
  affiliates: false,
  // Where the page gets its forecast:
  //   "live" = asks Open-Meteo from the phone (today, non-commercial)
  //   "file" = reads data/latest/<city>.json, prepared each morning by the daily job from the free
  //            sources (Copernicus + MET Norway). Used once the site moves to Cloudflare.
  dataMode: "file",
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
  "abu-dhabi": {
    clear: [
      { title: "Sheikh Zayed Grand Mosque", note: "White marble against a blue sky", url: "" },
      { title: "Observation Deck at 300, Etihad Towers", note: "Corniche views reach furthest today", url: "" },
      { title: "Mangrove kayaking", note: "Calm water and clear light", url: "" },
    ],
    hazy: [
      { title: "Louvre Abu Dhabi", note: "Art under the dome, whatever the sky", url: "" },
      { title: "Ferrari World, Yas Island", note: "Mostly indoors", url: "" },
      { title: "The National Aquarium", note: "A good indoor plan for a gray day", url: "" },
    ],
  },
  doha: {
    clear: [
      { title: "Dhow cruise along the Corniche", note: "West Bay skyline at its sharpest", url: "" },
      { title: "Desert safari to the Inland Sea", note: "Dunes meet the sea under clear skies", url: "" },
      { title: "Banana Island day trip", note: "Bright water and views back to the city", url: "" },
    ],
    hazy: [
      { title: "Museum of Islamic Art", note: "Indoors, with the bay outside the windows", url: "" },
      { title: "National Museum of Qatar", note: "A full indoor morning", url: "" },
      { title: "3-2-1 Qatar Olympic and Sports Museum", note: "Interactive and indoors", url: "" },
    ],
  },
  muscat: {
    clear: [
      { title: "Daymaniyat Islands snorkelling trip", note: "Clear water and long views", url: "" },
      { title: "Dolphin-watching boat tour", note: "Calm, bright mornings are best", url: "" },
      { title: "Wadi Shab day trip", note: "Turquoise pools under a blue sky", url: "" },
    ],
    hazy: [
      { title: "Sultan Qaboos Grand Mosque", note: "The interior is the highlight", url: "" },
      { title: "Royal Opera House Muscat tour", note: "An indoor plan for a hazy day", url: "" },
      { title: "National Museum of Oman", note: "Oman's history, indoors", url: "" },
    ],
  },
  riyadh: {
    clear: [
      { title: "Edge of the World day trip", note: "The cliffs need a clear horizon", url: "" },
      { title: "Kingdom Centre Sky Bridge", note: "City views are best on clear days", url: "" },
    ],
    hazy: [
      { title: "National Museum of Saudi Arabia", note: "A full indoor morning", url: "" },
      { title: "Diriyah, At-Turaif at sunset", note: "Soft light suits the mud-brick walls", url: "" },
    ],
  },
};
