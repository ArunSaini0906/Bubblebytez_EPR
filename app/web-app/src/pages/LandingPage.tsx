import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { Check, Zap, Crown, Building2, ArrowRight, Shield, BarChart3, Users, BookOpen } from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";

const plans = [
  {
    name: "Basic",
    key: "basic" as const,
    price: "₹29",
    period: "/month",
    icon: Zap,
    features: ["Students Management", "Attendance Tracking", "Timetable", "Homework"],
    color: "border-border",
  },
  {
    name: "Professional",
    key: "pro" as const,
    price: "₹79",
    period: "/month",
    icon: Crown,
    features: ["Everything in Basic", "Finance Module", "Analytics & Reports", "Library Management", "Assignments & Exams"],
    color: "border-primary",
    popular: true,
  },
  {
    name: "Enterprise",
    key: "enterprise" as const,
    price: "₹199",
    period: "/month",
    icon: Building2,
    features: ["Everything in Pro", "Unlimited Modules", "Priority Support", "Custom Branding", "API Access", "Multi-campus"],
    color: "border-accent",
  },
];

const features = [
  { icon: Users, title: "Student Management", desc: "Track students, classes, and academic records" },
  { icon: BarChart3, title: "Analytics & Reports", desc: "Deep insights into institutional performance" },
  { icon: Shield, title: "Role-Based Access", desc: "Admin, Teacher, Student, Staff & Parent portals" },
  { icon: BookOpen, title: "Library & Academics", desc: "Manage books, assignments, and exams" },
];

export default function LandingPage() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-background">
      {/* Navbar */}
      <nav className="border-b border-border bg-card/80 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
          <BrandLogo imageClassName="h-9 w-9" />
          <div className="flex items-center gap-3">
            <button onClick={() => navigate("/login")} className="px-4 py-2 text-sm font-medium text-muted-foreground hover:text-foreground transition-colors">
              Sign In
            </button>
            <button onClick={() => navigate("/onboarding")} className="px-4 py-2 bg-primary text-primary-foreground rounded-lg text-sm font-medium hover:bg-primary/90 transition-colors">
              Get Started
            </button>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="max-w-6xl mx-auto px-6 py-20 text-center">
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.6 }}>
          <span className="inline-block px-3 py-1 bg-primary/10 text-primary text-xs font-medium rounded-full mb-6">
            🎓 Multi-Tenant School ERP
          </span>
          <h1 className="text-4xl md:text-5xl font-bold text-foreground leading-tight mb-4">
            Manage Your Institute<br />With <span className="text-primary">Bubblebytez</span>
          </h1>
          <p className="text-lg text-muted-foreground max-w-2xl mx-auto mb-8">
            A complete school management platform with role-based portals, subscription plans, and dynamic branding for every institution.
          </p>
          <div className="flex items-center justify-center gap-3">
            <button onClick={() => navigate("/onboarding")} className="px-6 py-3 bg-primary text-primary-foreground rounded-lg font-medium hover:bg-primary/90 transition-colors flex items-center gap-2">
              Start Free Trial <ArrowRight className="w-4 h-4" />
            </button>
            <button onClick={() => navigate("/login")} className="px-6 py-3 bg-card text-foreground border border-border rounded-lg font-medium hover:bg-muted transition-colors">
              Sign In
            </button>
          </div>
        </motion.div>
      </section>

      {/* Features */}
      <section className="max-w-6xl mx-auto px-6 py-16">
        <h2 className="text-2xl font-bold text-foreground text-center mb-10">Everything You Need</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((f, i) => (
            <motion.div key={f.title} initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}
              className="bg-card rounded-xl border border-border p-6">
              <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center mb-4">
                <f.icon className="w-5 h-5 text-primary" />
              </div>
              <h3 className="text-base font-semibold text-foreground mb-1">{f.title}</h3>
              <p className="text-sm text-muted-foreground">{f.desc}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Pricing */}
      <section className="max-w-6xl mx-auto px-6 py-16" id="pricing">
        <h2 className="text-2xl font-bold text-foreground text-center mb-2">Simple Pricing</h2>
        <p className="text-muted-foreground text-center mb-10">Choose the plan that fits your institution</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {plans.map((p) => (
            <motion.div key={p.key} initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }}
              className={`relative bg-card rounded-xl border-2 ${p.popular ? "border-primary" : "border-border"} p-6 flex flex-col`}>
              {p.popular && (
                <span className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 bg-primary text-primary-foreground text-xs font-medium rounded-full">
                  Most Popular
                </span>
              )}
              <div className="flex items-center gap-2 mb-4">
                <p.icon className="w-5 h-5 text-primary" />
                <h3 className="text-lg font-semibold text-foreground">{p.name}</h3>
              </div>
              <div className="mb-6">
                <span className="text-3xl font-bold text-foreground">{p.price}</span>
                <span className="text-muted-foreground text-sm">{p.period}</span>
              </div>
              <ul className="space-y-2.5 flex-1 mb-6">
                {p.features.map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Check className="w-4 h-4 text-primary shrink-0" /> {f}
                  </li>
                ))}
              </ul>
              <button onClick={() => navigate(`/onboarding?plan=${p.key}`)}
                className="w-full py-2.5 rounded-lg text-sm font-medium bg-primary text-primary-foreground hover:bg-primary/90 transition-colors">
                Get Started
              </button>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border py-8 mt-16">
        <div className="max-w-6xl mx-auto px-6 text-center text-sm text-muted-foreground">
          © {new Date().getFullYear()} Bubblebytez. All rights reserved.
        </div>
      </footer>
    </div>
  );
}
