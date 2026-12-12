import {
  Coffee,
  Sparkles,
  Briefcase,
  Moon,
  Wine,
  Compass,
} from 'lucide-react';

/**
 * Shared occasion list used across AI Stylist and Outfit Matcher.
 * Maps each editorial occasion to both the Stylist API `occasion` string
 * and the Wardrobe Matcher `occasion_tag`.
 */
export const OCCASIONS = [
  {
    id: 'Casual',
    label: 'Casual',
    description: 'Relaxed everyday ease',
    stylistValue: 'Casual',
    matcherTag: 'casual',
    icon: Coffee,
  },
  {
    id: 'Smart Casual',
    label: 'Smart casual',
    description: 'Polished yet effortless',
    stylistValue: 'Smart Casual',
    matcherTag: 'casual',
    icon: Sparkles,
  },
  {
    id: 'Office / Formal',
    label: 'Office & formal',
    description: 'Tailored and structured',
    stylistValue: 'Office / Formal',
    matcherTag: 'formal',
    icon: Briefcase,
  },
  {
    id: 'Date Night',
    label: 'Date night',
    description: 'Warm contrast for evening',
    stylistValue: 'Date Night',
    matcherTag: 'party',
    icon: Wine,
  },
  {
    id: 'Party',
    label: 'Party',
    description: 'Statement pieces',
    stylistValue: 'Party',
    matcherTag: 'party',
    icon: Moon,
  },
  {
    id: 'Streetwear',
    label: 'Streetwear',
    description: 'Contemporary urban layers',
    stylistValue: 'Streetwear',
    matcherTag: 'sporty',
    icon: Compass,
  },
];
