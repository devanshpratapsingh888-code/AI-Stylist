export const GARMENT_FALLBACK_IMAGE =
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="300" height="400" viewBox="0 0 300 400"><rect width="300" height="400" fill="#F3EFE7"/><text x="50%" y="50%" dominant-baseline="middle" text-anchor="middle" fill="#5C665F" font-family="sans-serif" font-size="14">Image unavailable</text></svg>`
  );

/**
 * Normalizes backend garment categories (e.g. "Tshirt", "Shirt", "Jeans")
 * into canonical closet categories so counts and filters stay accurate.
 */
export function normalizeGarmentCategory(rawCategory) {
  const value = (rawCategory || '').toLowerCase().trim();
  if (!value) return 'top';

  if (['top', 'tops', 'tshirt', 't-shirt', 'tee', 'shirt', 'blouse', 'knitwear', 'sweater', 'polo', 'camisole', 'kurta', 'tunic'].includes(value)) {
    return 'top';
  }
  if (['bottom', 'bottoms', 'pants', 'pant', 'jeans', 'trousers', 'trouser', 'chino', 'chinos', 'skirt', 'shorts', 'leggings', 'cargo'].includes(value)) {
    return 'bottom';
  }
  if (['dress', 'dresses', 'midi dress', 'slip dress', 'sundress', 'gown', 'one-piece'].includes(value)) {
    return 'dress';
  }
  if (['outerwear', 'jacket', 'jackets', 'coat', 'coats', 'blazer', 'blazers', 'overcoat', 'bomber', 'cardigan', 'sweatshirt', 'hoodie'].includes(value)) {
    return 'outerwear';
  }
  if (['shoes', 'shoe', 'footwear', 'sneakers', 'sneaker', 'boots', 'boot', 'loafers', 'loafer', 'oxfords', 'heels', 'sandals'].includes(value)) {
    return 'shoes';
  }
  if (['accessory', 'accessories', 'bag', 'belt', 'hat', 'scarf', 'watch'].includes(value)) {
    return 'accessory';
  }
  return value;
}

const CATEGORY_DISPLAY_NAMES = {
  top: 'Top',
  bottom: 'Bottoms',
  dress: 'Dress',
  outerwear: 'Outerwear',
  shoes: 'Shoes',
  accessory: 'Accessory',
};

/**
 * Formats a readable garment title like "Blue T-shirt" or "Light blue bottoms".
 */
export function formatGarmentTitle(item) {
  if (!item) return 'Garment';
  if (item.name && item.name.trim()) return item.name.trim();

  const rawCat = (item.category || '').trim();
  const normalized = normalizeGarmentCategory(rawCat);
  let catLabel = rawCat;

  if (rawCat.toLowerCase() === 'tshirt' || rawCat.toLowerCase() === 't-shirt') {
    catLabel = 'T-shirt';
  } else if (CATEGORY_DISPLAY_NAMES[normalized] && rawCat.toLowerCase() === normalized) {
    catLabel = normalized === 'bottom' ? 'trousers' : normalized;
  } else if (rawCat) {
    catLabel = rawCat.toLowerCase();
  } else {
    catLabel = 'garment';
  }

  const color = (item.color || '').trim();
  const combined = color ? `${color} ${catLabel}` : catLabel;
  return combined.charAt(0).toUpperCase() + combined.slice(1);
}

const COLOR_HEX_MAP = {
  black: '#1A1A1A',
  white: '#F8F8F6',
  blue: '#2B5B84',
  'light blue': '#7DA6C8',
  'navy blue': '#1C2E4A',
  navy: '#1C2E4A',
  red: '#A83232',
  green: '#2E6B4F',
  olive: '#556B2F',
  emerald: '#2D7A56',
  sage: '#8FB89B',
  beige: '#D8C8AE',
  cream: '#F3ECE0',
  camel: '#C19A6B',
  khaki: '#B5A67D',
  brown: '#7A4B2A',
  terracotta: '#B85A43',
  rust: '#8B3A1A',
  coral: '#D97264',
  pink: '#D88FA3',
  yellow: '#D9AE38',
  mustard: '#C9972C',
  grey: '#7C8280',
  gray: '#7C8280',
  charcoal: '#3E4442',
  lavender: '#9B82C4',
  purple: '#6B4E90',
  maroon: '#6E2632',
  tan: '#C49D74',
  orange: '#D26B32',
};

/**
 * Resolves multi-word or named garment colors ("Light Blue", "Terracotta", etc.)
 * to an accurate CSS color hex for swatches.
 */
export function resolveColorHex(colorName) {
  if (!colorName) return '#D5CEC0';
  const key = colorName.toLowerCase().trim();
  if (COLOR_HEX_MAP[key]) return COLOR_HEX_MAP[key];
  if (key.startsWith('#')) return key;
  for (const [name, hex] of Object.entries(COLOR_HEX_MAP)) {
    if (key.includes(name)) return hex;
  }
  return '#D5CEC0';
}

/**
 * Formats season/palette strings in consistent sentence case, e.g. "cool_summer" -> "Cool summer".
 */
export function formatSentenceCase(value) {
  if (!value) return '';
  const cleaned = String(value).replace(/_/g, ' ').trim().toLowerCase();
  return cleaned.charAt(0).toUpperCase() + cleaned.slice(1);
}
