// Central content for the Lanos site so components stay presentational.

export const COMPANY = {
  name: "Lanos IT Solutions",
  legal: "Lanos IT Solutions Private Limited",
  tagline: "If you can dream, we can build it — with today's tech or tomorrow's innovations.",
  city: "Makroniya, Sagar",
  state: "Madhya Pradesh, India",
  website: "lanossolutions.com",
  email: "hello@lanossolutions.com",
  founded: 2019,
  employees: "11–50",
  mapsLink: "https://maps.app.goo.gl/LecHcUg8VPbkCCy1A",
  mapEmbed:
    "https://maps.google.com/maps?q=Makroniya%2C%20Sagar%2C%20Madhya%20Pradesh%2C%20India&t=&z=13&ie=UTF8&iwloc=&output=embed",
};

export const FOUNDER = {
  name: "Pavan Karoliya",
  role: "Founder & CEO",
  subRole: "Software Engineering Educator",
  image: "/images/founder.jpg",
  quote:
    "I believe the best way to learn technology is to build with it — hands-on, in the real world, with mentors beside you.",
  bio: [
    "Pavan Karoliya is a passionate tech entrepreneur, innovator and the founder of Lanos IT Solutions Private Limited — a forward-thinking company committed to building the next generation of technology professionals, digital innovators and product creators.",
    "Since beginning his entrepreneurial journey in 2019, he has focused on bridging the gap between education, innovation and implementation through a hands-on approach to technical training and real client work.",
  ],
  stats: [
    { value: "2019", label: "Founded" },
    { value: "5k+", label: "Learners mentored" },
    { value: "40+", label: "Live projects" },
  ],
};

export const HERO_IMAGES = [
  { src: "/images/hero-1.jpg", alt: "A young professional building their career in a modern office" },
  { src: "/images/hero-2.jpg", alt: "Students collaborating on a project in a bright coworking space" },
  { src: "/images/hero-3.jpg", alt: "A mock technical interview in progress" },
  { src: "/images/hero-4.jpg", alt: "Young professionals celebrating a career milestone" },
];

// Hanging "programme" cards — mirrored after the reference card design.
export const PROGRAM_CARDS = [
  {
    id: "internship",
    eyebrow: "PROGRAM / INTERNSHIP",
    code: "001",
    image: "/images/card-1.jpg",
    name: "Live Internships",
    role: "Ship real client projects",
    backTitle: "Live Internships",
    backText:
      "Work alongside mentors on real products for real clients. Build a portfolio that hiring managers actually trust.",
    points: ["Real client work", "Team & code review", "Completion certificate"],
  },
  {
    id: "interviews",
    eyebrow: "PROGRAM / INTERVIEWS",
    code: "002",
    image: "/images/card-2.jpg",
    name: "Interview Mastery",
    role: "Mocks, rubrics & feedback",
    backTitle: "Interview Mastery",
    backText:
      "Practise technical and HR rounds with structured rubrics and instant, evidence-based feedback on every answer.",
    points: ["Unlimited mock rounds", "Rubric scoring", "Answer playbooks"],
  },
  {
    id: "study",
    eyebrow: "PROGRAM / STUDY",
    code: "003",
    image: "/images/card-3.jpg",
    name: "Study & Quizzes",
    role: "Courses, tests & tracking",
    backTitle: "Study & Quizzes",
    backText:
      "A curated library of courses, notes, tests and weekly quizzes with progress tracking so nothing slips through.",
    points: ["Structured roadmaps", "Weekly quizzes", "Progress analytics"],
  },
  {
    id: "communication",
    eyebrow: "PROGRAM / COMMUNICATION",
    code: "004",
    image: "/images/card-4.jpg",
    name: "Communication Lab",
    role: "Speak, write & present",
    backTitle: "Communication Lab",
    backText:
      "Sharpen spoken English, group discussion, email writing and presentation skills — the soft edge that gets you hired.",
    points: ["Spoken practice", "Group discussions", "Presentation drills"],
  },
];

export const PLANS = [
  {
    id: "silver",
    name: "Silver",
    tone: "silver",
    tagline: "Start your journey",
    monthly: 499,
    yearly: 4990,
    features: [
      "Internship programme access",
      "Full study library & notes",
      "Weekly quizzes & practice",
      "1 mock interview / month",
      "Community access",
    ],
    cta: "Choose Silver",
  },
  {
    id: "gold",
    name: "Gold",
    tone: "gold",
    tagline: "Most popular",
    popular: true,
    monthly: 999,
    yearly: 9990,
    features: [
      "Everything in Silver",
      "Unlimited mock interviews",
      "Full test series & assessments",
      "Communication skills lab",
      "Live projects with mentors",
      "Career guidance sessions",
    ],
    cta: "Choose Gold",
  },
  {
    id: "diamond",
    name: "Diamond",
    tone: "diamond",
    tagline: "Go all in",
    monthly: 1999,
    yearly: 19990,
    features: [
      "Everything in Gold",
      "1:1 personal mentorship",
      "Guaranteed internship referral",
      "Placement & hiring support",
      "Resume & portfolio review",
      "Priority doubt solving",
    ],
    cta: "Choose Diamond",
  },
];

export const NAV_LINKS = [
  { href: "#programs", label: "Programmes" },
  { href: "#membership", label: "Membership" },
  { href: "#founder", label: "Founder" },
  { href: "#visit", label: "Visit us" },
];
