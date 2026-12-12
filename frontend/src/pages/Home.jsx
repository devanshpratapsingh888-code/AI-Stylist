import React from 'react';
import { Link } from 'react-router-dom';
import { Sparkles, Shirt, Palette } from 'lucide-react';

const Home = () => {
  return (
    <div className="min-h-[calc(100vh-5rem)] flex flex-col items-center justify-center px-4 py-16">
      <div className="text-center max-w-3xl mx-auto space-y-8">
        <div className="w-20 h-20 bg-gradient-to-br from-forest-800 to-forest-600 text-cream-50 rounded-2xl flex items-center justify-center font-serif font-bold text-5xl shadow-elevated mx-auto animate-float">
          F
        </div>

        <div className="space-y-4">
          <p className="badge-pill mx-auto w-fit">FitSense Studio</p>
          <h1 className="font-serif text-4xl sm:text-5xl font-semibold text-ink tracking-tight">
            Your personal <span className="text-forest-700 italic">AI stylist</span>
          </h1>
          <p className="text-lg text-ink-muted leading-relaxed max-w-2xl mx-auto">
            Color analysis from a single photo, curated catalog outfits, and a smart wardrobe matcher — designed in forest green and warm cream.
          </p>
        </div>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
          <Link to="/stylist" className="btn-primary w-full sm:w-auto text-base px-8">
            <Sparkles className="w-4 h-4" />
            Start color analysis
          </Link>
          <Link to="/recommend" className="btn-secondary w-full sm:w-auto text-base px-8">
            Match my wardrobe
          </Link>
        </div>

        <div className="mt-12 grid grid-cols-1 md:grid-cols-3 gap-5 text-left">
          {[
            { icon: Palette, title: 'Seasonal palettes', desc: 'Undertone-aware color chips and outfits tuned to your season.' },
            { icon: Shirt, title: 'Wardrobe intelligence', desc: 'CLIP tagging and embedding-based pairing from your closet.' },
            { icon: Sparkles, title: 'Curated lookbook', desc: 'Save favorites and share stylist notes in one tap.' },
          ].map(({ icon: Icon, title, desc }) => (
            <div key={title} className="surface-card-hover p-6 space-y-3">
              <div className="w-10 h-10 rounded-xl bg-forest-50 text-forest-700 flex items-center justify-center">
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="font-semibold text-ink">{title}</h3>
              <p className="text-ink-faint text-sm leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default Home;
