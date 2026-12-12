import os
import csv
import json
import sqlite3
import logging
from typing import List, Dict, Any, Optional
from app.db.database import get_db
from app.models.catalog import CatalogItem
from app.services.sub_categories import normalise_sub_category

logger = logging.getLogger(__name__)

# Curated High-Quality Catalog Items with aesthetic fashion photography
SEED_CATALOG = [
    # --- MEN: TOPS ---
    {
        "id": "m_top_01",
        "name": "Classic Rust Terracotta Overshirt",
        "gender": "Men",
        "category": "top",
        "sub_category": "Overshirt",
        "color": "terracotta",
        "palette_family": "warm_autumn",
        "season": "Fall",
        "usage": "Casual",
        "price": "$58",
        "image_url": "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_top_02",
        "name": "Crisp White Oxford Cotton Shirt",
        "gender": "Men",
        "category": "top",
        "sub_category": "Shirt",
        "color": "white",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$65",
        "image_url": "https://images.unsplash.com/photo-1602810318383-e386cc2a3ccf?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_top_03",
        "name": "Deep Olive Green Waffle Knit Crewneck",
        "gender": "Men",
        "category": "top",
        "sub_category": "Knitwear",
        "color": "olive",
        "palette_family": "warm_autumn",
        "season": "Winter",
        "usage": "Casual",
        "price": "$72",
        "image_url": "https://images.unsplash.com/photo-1618354691373-d851c5c3a990?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_top_04",
        "name": "Cobalt Blue Structured Polo",
        "gender": "Men",
        "category": "top",
        "sub_category": "Polo",
        "color": "blue",
        "palette_family": "cool_winter",
        "season": "Summer",
        "usage": "Smart Casual",
        "price": "$48",
        "image_url": "https://images.unsplash.com/photo-1581655353564-df123a1eb820?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_top_05",
        "name": "Warm Peach Coral Linen Resort Shirt",
        "gender": "Men",
        "category": "top",
        "sub_category": "Shirt",
        "color": "coral",
        "palette_family": "warm_spring",
        "season": "Summer",
        "usage": "Casual",
        "price": "$52",
        "image_url": "https://images.unsplash.com/photo-1598033129183-c4f50c736f10?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_top_06",
        "name": "Slate Blue Minimalist T-Shirt",
        "gender": "Men",
        "category": "top",
        "sub_category": "T-Shirt",
        "color": "blue",
        "palette_family": "cool_summer",
        "season": "Summer",
        "usage": "Casual",
        "price": "$34",
        "image_url": "https://images.unsplash.com/photo-1521572267360-ee0c2909d518?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_top_07",
        "name": "Mustard Gold Heavyweight Tee",
        "gender": "Men",
        "category": "top",
        "sub_category": "T-Shirt",
        "color": "mustard",
        "palette_family": "warm_autumn",
        "season": "All-Season",
        "usage": "Streetwear",
        "price": "$38",
        "image_url": "https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_top_08",
        "name": "Jet Black Tailored Dress Shirt",
        "gender": "Men",
        "category": "top",
        "sub_category": "Shirt",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Party",
        "price": "$78",
        "image_url": "https://images.unsplash.com/photo-1620012253295-c15c429fbb41?auto=format&fit=crop&w=600&q=80"
    },

    # --- MEN: BOTTOMS ---
    {
        "id": "m_bot_01",
        "name": "Relaxed Straight Vintage Blue Jeans",
        "gender": "Men",
        "category": "bottom",
        "sub_category": "Jeans",
        "color": "blue",
        "palette_family": "cool_summer",
        "season": "All-Season",
        "usage": "Casual",
        "price": "$78",
        "image_url": "https://images.unsplash.com/photo-1542272604-787c3835535d?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_bot_02",
        "name": "Tailored Cream Pleated Chinos",
        "gender": "Men",
        "category": "bottom",
        "sub_category": "Chinos",
        "color": "beige",
        "palette_family": "warm_spring",
        "season": "All-Season",
        "usage": "Smart Casual",
        "price": "$84",
        "image_url": "https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_bot_03",
        "name": "Charcoal Grey Slim Suit Trousers",
        "gender": "Men",
        "category": "bottom",
        "sub_category": "Trousers",
        "color": "grey",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$95",
        "image_url": "https://images.unsplash.com/photo-1506629082955-511b1aa562c8?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_bot_04",
        "name": "Rich Khaki Cargo Utility Pants",
        "gender": "Men",
        "category": "bottom",
        "sub_category": "Cargo",
        "color": "khaki",
        "palette_family": "warm_autumn",
        "season": "All-Season",
        "usage": "Streetwear",
        "price": "$82",
        "image_url": "https://images.unsplash.com/photo-1517445312882-bc9910d016b7?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_bot_05",
        "name": "Pitch Black Minimalist Denim",
        "gender": "Men",
        "category": "bottom",
        "sub_category": "Jeans",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Party",
        "price": "$88",
        "image_url": "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?auto=format&fit=crop&w=600&q=80"
    },

    # --- MEN: OUTERWEAR ---
    {
        "id": "m_out_01",
        "name": "Warm Camel Wool Blend Overcoat",
        "gender": "Men",
        "category": "outerwear",
        "sub_category": "Overcoat",
        "color": "camel",
        "palette_family": "warm_autumn",
        "season": "Winter",
        "usage": "Formal",
        "price": "$180",
        "image_url": "https://images.unsplash.com/photo-1544441893-675973e31985?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_out_02",
        "name": "Midnight Black Structured Blazer",
        "gender": "Men",
        "category": "outerwear",
        "sub_category": "Blazer",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$150",
        "image_url": "https://images.unsplash.com/photo-1507679799987-c73779587ccf?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_out_03",
        "name": "Classic Vintage Denim Trucker Jacket",
        "gender": "Men",
        "category": "outerwear",
        "sub_category": "Jacket",
        "color": "blue",
        "palette_family": "cool_summer",
        "season": "Spring",
        "usage": "Casual",
        "price": "$110",
        "image_url": "https://images.unsplash.com/photo-1576995853123-5a10305d93c0?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_out_04",
        "name": "Earthy Olive Flight Bomber Jacket",
        "gender": "Men",
        "category": "outerwear",
        "sub_category": "Bomber",
        "color": "olive",
        "palette_family": "warm_autumn",
        "season": "Fall",
        "usage": "Streetwear",
        "price": "$125",
        "image_url": "https://images.unsplash.com/photo-1551028719-00167b16eac5?auto=format&fit=crop&w=600&q=80"
    },

    # --- MEN: SHOES ---
    {
        "id": "m_sho_01",
        "name": "Clean Minimalist White Leather Sneakers",
        "gender": "Men",
        "category": "shoes",
        "sub_category": "Sneakers",
        "color": "white",
        "palette_family": "neutral",
        "season": "All-Season",
        "usage": "Casual",
        "price": "$95",
        "image_url": "https://images.unsplash.com/photo-1549298916-b41d501d3772?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_sho_02",
        "name": "Cognac Brown Leather Penny Loafers",
        "gender": "Men",
        "category": "shoes",
        "sub_category": "Loafers",
        "color": "brown",
        "palette_family": "warm_autumn",
        "season": "All-Season",
        "usage": "Smart Casual",
        "price": "$135",
        "image_url": "https://images.unsplash.com/photo-1614252369475-531eba835eb1?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_sho_03",
        "name": "Polished Black Oxford Dress Shoes",
        "gender": "Men",
        "category": "shoes",
        "sub_category": "Oxfords",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$145",
        "image_url": "https://images.unsplash.com/photo-1533867617858-e7b97e060509?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_sho_04",
        "name": "Chelsea Suede Sand Boots",
        "gender": "Men",
        "category": "shoes",
        "sub_category": "Boots",
        "color": "beige",
        "palette_family": "warm_spring",
        "season": "Fall",
        "usage": "Casual",
        "price": "$140",
        "image_url": "https://images.unsplash.com/photo-1638247025967-b4e38f787b76?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "m_sho_05",
        "name": "Tan Leather Dress Loafers",
        "gender": "Men",
        "category": "shoes",
        "sub_category": "Loafers",
        "color": "tan",
        "palette_family": "warm_spring",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$130",
        "image_url": "https://images.unsplash.com/photo-1614252369475-531eba835eb1?auto=format&fit=crop&w=600&q=80"
    },

    # --- WOMEN: TOPS ---
    {
        "id": "w_top_07",
        "name": "Olive Oversized Cotton Tee",
        "gender": "Women",
        "category": "top",
        "sub_category": "T-Shirt",
        "color": "olive",
        "palette_family": "warm_autumn",
        "season": "All-Season",
        "usage": "Streetwear",
        "price": "$36",
        "image_url": "https://images.unsplash.com/photo-1576566588028-4147f3842f27?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_top_01",
        "name": "Warm Terracotta Silk Wrap Blouse",
        "gender": "Women",
        "category": "top",
        "sub_category": "Blouse",
        "color": "terracotta",
        "palette_family": "warm_autumn",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$68",
        "image_url": "https://images.unsplash.com/photo-1564257631407-4deb1f99d992?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_top_02",
        "name": "Emerald Green Satin Cami Top",
        "gender": "Women",
        "category": "top",
        "sub_category": "Camisole",
        "color": "emerald",
        "palette_family": "cool_winter",
        "season": "Summer",
        "usage": "Party",
        "price": "$45",
        "image_url": "https://images.unsplash.com/photo-1551163943-3f6a855d1153?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_top_03",
        "name": "Warm Coral Ribbed Knit Top",
        "gender": "Women",
        "category": "top",
        "sub_category": "Knitwear",
        "color": "coral",
        "palette_family": "warm_spring",
        "season": "Spring",
        "usage": "Casual",
        "price": "$42",
        "image_url": "https://images.unsplash.com/photo-1576566588028-4147f3842f27?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_top_04",
        "name": "Dusty Rose Linen Button-Down Shirt",
        "gender": "Women",
        "category": "top",
        "sub_category": "Shirt",
        "color": "pink",
        "palette_family": "cool_summer",
        "season": "Summer",
        "usage": "Smart Casual",
        "price": "$55",
        "image_url": "https://images.unsplash.com/photo-1598554747436-c9293d6a588f?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_top_05",
        "name": "Cozy Cream Cashmere Turtleneck",
        "gender": "Women",
        "category": "top",
        "sub_category": "Sweater",
        "color": "cream",
        "palette_family": "warm_spring",
        "season": "Winter",
        "usage": "Casual",
        "price": "$89",
        "image_url": "https://images.unsplash.com/photo-1576871337622-98d48d1cf531?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_top_06",
        "name": "Cobalt Blue Structured Peplum Top",
        "gender": "Women",
        "category": "top",
        "sub_category": "Blouse",
        "color": "blue",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$62",
        "image_url": "https://images.unsplash.com/photo-1503342394128-c104d54dba01?auto=format&fit=crop&w=600&q=80"
    },

    # --- WOMEN: BOTTOMS ---
    {
        "id": "w_bot_01",
        "name": "High-Waisted Wide Leg Tailored Trousers",
        "gender": "Women",
        "category": "bottom",
        "sub_category": "Trousers",
        "color": "beige",
        "palette_family": "warm_autumn",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$85",
        "image_url": "https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_bot_02",
        "name": "Classic Indigo Straight Cut Denim",
        "gender": "Women",
        "category": "bottom",
        "sub_category": "Jeans",
        "color": "blue",
        "palette_family": "cool_summer",
        "season": "All-Season",
        "usage": "Casual",
        "price": "$79",
        "image_url": "https://images.unsplash.com/photo-1582552938357-32b906df40cb?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_bot_03",
        "name": "Pleated Olive Green Midi Skirt",
        "gender": "Women",
        "category": "bottom",
        "sub_category": "Skirt",
        "color": "olive",
        "palette_family": "warm_autumn",
        "season": "All-Season",
        "usage": "Smart Casual",
        "price": "$65",
        "image_url": "https://images.unsplash.com/photo-1583496661160-fb5886a0aaaa?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_bot_04",
        "name": "Jet Black Cigarette Ankle Pants",
        "gender": "Women",
        "category": "bottom",
        "sub_category": "Pants",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$75",
        "image_url": "https://images.unsplash.com/photo-1509551388413-e18d0ac5d495?auto=format&fit=crop&w=600&q=80"
    },

    # --- WOMEN: DRESSES ---
    {
        "id": "w_drs_01",
        "name": "Terracotta Rust Linen Tiered Midi Dress",
        "gender": "Women",
        "category": "dress",
        "sub_category": "Midi Dress",
        "color": "terracotta",
        "palette_family": "warm_autumn",
        "season": "Summer",
        "usage": "Casual",
        "price": "$95",
        "image_url": "https://images.unsplash.com/photo-1572804013309-59a88b7e92f1?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_drs_02",
        "name": "Emerald Jewel Tone Slip Evening Dress",
        "gender": "Women",
        "category": "dress",
        "sub_category": "Slip Dress",
        "color": "emerald",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Party",
        "price": "$120",
        "image_url": "https://images.unsplash.com/photo-1595777457583-95e059d581b8?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_drs_03",
        "name": "Soft Sage Floral Wrap Sundress",
        "gender": "Women",
        "category": "dress",
        "sub_category": "Sundress",
        "color": "sage",
        "palette_family": "cool_summer",
        "season": "Spring",
        "usage": "Casual",
        "price": "$85",
        "image_url": "https://images.unsplash.com/photo-1515372039744-b8f02a3ae446?auto=format&fit=crop&w=600&q=80"
    },

    # --- WOMEN: OUTERWEAR ---
    {
        "id": "w_out_01",
        "name": "Double-Breasted Camel Wool Coat",
        "gender": "Women",
        "category": "outerwear",
        "sub_category": "Coat",
        "color": "camel",
        "palette_family": "warm_autumn",
        "season": "Winter",
        "usage": "Formal",
        "price": "$190",
        "image_url": "https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_out_02",
        "name": "Tailored Cream Linen Boyfriend Blazer",
        "gender": "Women",
        "category": "outerwear",
        "sub_category": "Blazer",
        "color": "cream",
        "palette_family": "warm_spring",
        "season": "Spring",
        "usage": "Smart Casual",
        "price": "$115",
        "image_url": "https://images.unsplash.com/photo-1548624149-f9b1859aa9d0?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_out_03",
        "name": "Chic Black Biker Leather Jacket",
        "gender": "Women",
        "category": "outerwear",
        "sub_category": "Leather Jacket",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "Fall",
        "usage": "Party",
        "price": "$160",
        "image_url": "https://images.unsplash.com/photo-1551028719-00167b16eac5?auto=format&fit=crop&w=600&q=80"
    },

    # --- WOMEN: SHOES ---
    {
        "id": "w_sho_01",
        "name": "Strappy Nude Block Heel Sandals",
        "gender": "Women",
        "category": "shoes",
        "sub_category": "Heels",
        "color": "beige",
        "palette_family": "warm_autumn",
        "season": "Summer",
        "usage": "Formal",
        "price": "$90",
        "image_url": "https://images.unsplash.com/photo-1543163521-1bf539c55dd2?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_sho_02",
        "name": "Retro Cream Tennis Court Sneakers",
        "gender": "Women",
        "category": "shoes",
        "sub_category": "Sneakers",
        "color": "white",
        "palette_family": "neutral",
        "season": "All-Season",
        "usage": "Casual",
        "price": "$85",
        "image_url": "https://images.unsplash.com/photo-1560769629-975ec94e6a86?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_sho_03",
        "name": "Sleek Pointed Black Ankle Boots",
        "gender": "Women",
        "category": "shoes",
        "sub_category": "Boots",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "Winter",
        "usage": "Party",
        "price": "$125",
        "image_url": "https://images.unsplash.com/photo-1543163521-1bf539c55dd2?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_sho_04",
        "name": "Classic Beige Pointed Court Heels",
        "gender": "Women",
        "category": "shoes",
        "sub_category": "Heels",
        "color": "beige",
        "palette_family": "warm_spring",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$110",
        "image_url": "https://images.unsplash.com/photo-1543163521-1bf539c55dd2?auto=format&fit=crop&w=600&q=80"
    },
    {
        "id": "w_sho_05",
        "name": "Black Leather Pointed Court Heels",
        "gender": "Women",
        "category": "shoes",
        "sub_category": "Heels",
        "color": "black",
        "palette_family": "cool_winter",
        "season": "All-Season",
        "usage": "Formal",
        "price": "$115",
        "image_url": "https://images.unsplash.com/photo-1543163521-1bf539c55dd2?auto=format&fit=crop&w=600&q=80"
    }
]

def _is_catalog_seed_disabled(db) -> bool:
    cur = db.execute("SELECT value FROM app_settings WHERE key = 'catalog_seed_disabled'")
    row = cur.fetchone()
    return bool(row and row["value"] == "1")


def clear_catalog() -> int:
    """
    Removes all catalog items and disables automatic seeding so the catalog stays empty
    until the user imports a dataset or restores the demo catalog.
    """
    with get_db() as db:
        cur = db.execute("SELECT COUNT(*) as count FROM catalog_items")
        row = cur.fetchone()
        removed = int(row["count"]) if row else 0
        db.execute("DELETE FROM catalog_items")
        db.execute(
            "INSERT OR REPLACE INTO app_settings (key, value) VALUES ('catalog_seed_disabled', '1')"
        )
        db.commit()
        logger.info("Cleared %s catalog items (auto-seed disabled).", removed)
        return removed


def restore_seed_catalog() -> int:
    """
    Clears the catalog and repopulates with the built-in curated seed items.
    """
    with get_db() as db:
        db.execute("DELETE FROM catalog_items")
        db.execute("DELETE FROM app_settings WHERE key = 'catalog_seed_disabled'")
        db.commit()
    return _insert_seed_catalog()


def normalise_existing_catalog_sub_categories() -> int:
    """
    Safely normalises sub_category values on existing catalog_items rows in place
    without deleting any imported or custom items.
    """
    updated = 0
    with get_db() as db:
        rows = db.execute("SELECT id, category, sub_category FROM catalog_items").fetchall()
        updates = []
        for r in rows:
            norm = normalise_sub_category(r["sub_category"], r["category"])
            if norm != (r["sub_category"] or ""):
                updates.append((norm, r["id"]))
        if updates:
            db.executemany("UPDATE catalog_items SET sub_category = ? WHERE id = ?", updates)
            db.commit()
            updated = len(updates)
    return updated


def _insert_seed_catalog() -> int:
    with get_db() as db:
        logger.info("Seeding catalog with %s items...", len(SEED_CATALOG))
        for item in SEED_CATALOG:
            norm_sub = normalise_sub_category(item.get("sub_category"), item["category"])
            db.execute("""
                INSERT OR REPLACE INTO catalog_items 
                (id, name, gender, category, sub_category, color, palette_family, season, usage, price, image_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item["id"],
                item["name"],
                item["gender"],
                item["category"],
                norm_sub,
                item["color"],
                item.get("palette_family"),
                item.get("season", "All-Season"),
                item.get("usage", "Casual"),
                item.get("price", "$49"),
                item["image_url"]
            ))
        db.commit()
        logger.info("Catalog seeded successfully.")
        return len(SEED_CATALOG)


def seed_catalog_if_empty():
    """
    Seeds the database with our curated fashion catalog if the table is empty,
    and ensures existing rows have normalised canonical sub_category values.
    """
    with get_db() as db:
        cur = db.execute("SELECT COUNT(*) as count FROM catalog_items")
        row = cur.fetchone()
        if row and row["count"] > 0:
            migrated = normalise_existing_catalog_sub_categories()
            if migrated:
                logger.info(f"Normalised sub_category on {migrated} existing catalog items.")
            logger.info(f"Catalog already contains {row['count']} items.")
            return row["count"]

        if _is_catalog_seed_disabled(db):
            logger.info("Catalog empty and auto-seed disabled; skipping seed.")
            return 0

    return _insert_seed_catalog()


def get_dataset_images_dir() -> Optional[str]:
    """
    Retrieves the configured directory where Kaggle/dataset images reside.
    """
    with get_db() as db:
        cur = db.execute("SELECT value FROM app_settings WHERE key = 'dataset_images_dir'")
        row = cur.fetchone()
        if row and row["value"] and os.path.isdir(row["value"]):
            return row["value"]

    # Fallback to common download locations
    common_paths = [
        r"C:\Users\ASUS\Downloads\archive\images",
        r"C:\Users\ASUS\Downloads\archive\myntradataset\images",
        os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "kaggle-images")
    ]
    for p in common_paths:
        if os.path.isdir(p):
            return p
    return None

def set_dataset_images_dir(path: str):
    """
    Persists the dataset images directory into the database.
    """
    with get_db() as db:
        db.execute(
            "INSERT OR REPLACE INTO app_settings (key, value) VALUES ('dataset_images_dir', ?)",
            (path,)
        )
        db.commit()

def fix_imported_kaggle_images():
    """
    Repairs image_url for existing imported Kaggle items to point to /catalog/image/{id}.jpg
    """
    with get_db() as db:
        cur = db.execute("SELECT id FROM catalog_items WHERE id LIKE 'kg_%'")
        rows = cur.fetchall()
        for r in rows:
            cid = r["id"]
            raw_id = cid.replace("kg_", "")
            db.execute(
                "UPDATE catalog_items SET image_url = ? WHERE id = ?",
                (f"/catalog/image/{raw_id}.jpg", cid)
            )
        db.commit()

REQUIRED_KAGGLE_COLUMNS = {
    "id",
    "gender",
    "masterCategory",
    "subCategory",
    "articleType",
    "baseColour",
    "productDisplayName",
}


def import_kaggle_dataset(
    styles_csv_path: str,
    images_dir: Optional[str] = None,
    max_items: int = 500,
    replace_existing: bool = False,
) -> Dict[str, Any]:
    """
    Imports items from Kaggle's Fashion Product Images dataset (styles.csv).
    Validates path, required CSV columns, image folder, and parsed rows before
    performing any database writes inside a single atomic transaction.
    """
    if not styles_csv_path or not os.path.isfile(styles_csv_path):
        raise FileNotFoundError(f"Styles CSV not found at: {styles_csv_path}")

    resolved_images_dir = None
    if images_dir:
        if not os.path.isdir(images_dir):
            raise FileNotFoundError(f"Images directory not found at: {images_dir}")
        resolved_images_dir = images_dir
    else:
        candidate_dir = os.path.join(os.path.dirname(styles_csv_path), "images")
        if os.path.isdir(candidate_dir):
            resolved_images_dir = candidate_dir

    # Color palette heuristics (derived from garment baseColour, never weather season)
    WARM_COLORS = {
        "red", "orange", "yellow", "brown", "beige", "khaki", "peach",
        "rust", "maroon", "olive", "tan", "copper", "cream", "mustard",
        "gold", "off white", "skin", "coral", "bronze",
    }
    COOL_COLORS = {
        "blue", "navy blue", "grey", "silver", "teal", "green", "purple",
        "lavender", "charcoal", "pink", "magenta", "turquoise blue", "sea green",
        "lime green", "steel", "burgundy", "mauve",
    }

    OUTERWEAR_TYPES = {
        "Jackets", "Blazers", "Coats", "Sweaters", "Sweatshirts",
        "Cardigan", "Shrug", "Waistcoat", "Nehru Jackets",
    }
    DRESS_TYPES = {"Dresses", "Jumpsuit", "Gowns"}
    TOP_TYPES = {"Tshirts", "Shirts", "Tops", "Kurtas", "Kurtis", "Tunics"}
    BOTTOM_TYPES = {
        "Jeans", "Trousers", "Track Pants", "Shorts", "Skirts",
        "Leggings", "Capris", "Patiala", "Salwar", "Churidar",
    }
    SHOE_TYPES = {
        "Casual Shoes", "Sports Shoes", "Formal Shoes",
        "Heels", "Flats", "Sandals", "Boots",
    }

    imported_count = 0
    skipped_count = 0
    batch = []

    with open(styles_csv_path, mode="r", encoding="utf-8", errors="ignore") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing a header row.")

        present_cols = {c.strip() for c in reader.fieldnames if c}
        missing_cols = sorted(REQUIRED_KAGGLE_COLUMNS - present_cols)
        if missing_cols:
            raise ValueError(
                f"CSV is missing required columns: {', '.join(missing_cols)}"
            )

        for row in reader:
            if max_items and imported_count >= max_items:
                break

            item_id = (row.get("id") or "").strip()
            if not item_id:
                skipped_count += 1
                continue

            gender = (row.get("gender") or "Unisex").strip()
            master_cat = (row.get("masterCategory") or "").strip()
            sub_cat = (row.get("subCategory") or "").strip()
            article_type = (row.get("articleType") or "").strip()
            base_colour = (row.get("baseColour") or "").strip().lower()
            season = (row.get("season") or "All-Season").strip()
            usage = (row.get("usage") or "Casual").strip()
            if usage in ("", "NA"):
                usage = "Casual"
            product_name = (row.get("productDisplayName") or "").strip()

            if not base_colour or base_colour in ("na", "multi") or not product_name:
                skipped_count += 1
                continue

            # Verify image exists and is non-empty
            if resolved_images_dir:
                img_path = os.path.join(resolved_images_dir, f"{item_id}.jpg")
                if not os.path.isfile(img_path) or os.path.getsize(img_path) < 1024:
                    skipped_count += 1
                    continue

            # Normalize Category strictly by garment type (excluding innerwear/flip-flops)
            cat = None
            if master_cat == "Apparel":
                if article_type in OUTERWEAR_TYPES:
                    cat = "outerwear"
                elif article_type in DRESS_TYPES:
                    cat = "dress"
                elif article_type in TOP_TYPES and sub_cat != "Innerwear":
                    cat = "top"
                elif article_type in BOTTOM_TYPES and sub_cat != "Innerwear":
                    cat = "bottom"
            elif master_cat == "Footwear" and article_type in SHOE_TYPES:
                cat = "shoes"

            if not cat:
                skipped_count += 1
                continue

            image_url = f"/catalog/image/{item_id}.jpg"

            if base_colour in WARM_COLORS:
                palette_family = (
                    "warm_autumn"
                    if base_colour in {"brown", "olive", "maroon", "rust", "khaki", "tan", "copper", "bronze"}
                    else "warm_spring"
                )
            elif base_colour in COOL_COLORS:
                palette_family = (
                    "cool_winter"
                    if base_colour in {"blue", "navy blue", "purple", "burgundy", "charcoal", "magenta"}
                    else "cool_summer"
                )
            else:
                palette_family = "neutral"

            batch.append((
                f"kg_{item_id}",
                product_name,
                gender,
                cat,
                normalise_sub_category(article_type or sub_cat, cat),
                base_colour,
                palette_family,
                season,
                usage,
                "",
                image_url,
            ))
            imported_count += 1

    if not batch:
        raise ValueError("No valid apparel or footwear rows found in the CSV.")

    removed_existing = 0
    with get_db() as db:
        try:
            db.execute("BEGIN")
            if replace_existing:
                cur = db.execute("SELECT COUNT(*) as count FROM catalog_items")
                row = cur.fetchone()
                removed_existing = int(row["count"]) if row else 0
                db.execute("DELETE FROM catalog_items")

            db.executemany("""
                INSERT OR REPLACE INTO catalog_items
                (id, name, gender, category, sub_category, color, palette_family, season, usage, price, image_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, batch)

            db.execute(
                "INSERT OR REPLACE INTO app_settings (key, value) VALUES ('catalog_seed_disabled', '1')"
            )
            if resolved_images_dir:
                db.execute(
                    "INSERT OR REPLACE INTO app_settings (key, value) VALUES ('dataset_images_dir', ?)",
                    (resolved_images_dir,),
                )
            db.commit()
        except Exception:
            db.rollback()
            raise

    return {
        "imported": imported_count,
        "skipped": skipped_count,
        "removed_existing": removed_existing,
        "total_catalog": get_total_catalog_count(),
    }

def get_total_catalog_count() -> int:
    with get_db() as db:
        cur = db.execute("SELECT COUNT(*) as count FROM catalog_items")
        row = cur.fetchone()
        return row["count"] if row else 0

def query_catalog(
    category: Optional[str] = None,
    gender: Optional[str] = None,
    usage: Optional[str] = None,
    color: Optional[str] = None,
    page: int = 1,
    limit: int = 50
) -> Dict[str, Any]:
    offset = (page - 1) * limit
    conditions = []
    params = []
    
    if category and category.lower() != "all":
        conditions.append("category = ?")
        params.append(category.lower())
        
    if gender and gender.lower() != "all":
        conditions.append("(gender = ? OR gender = 'Unisex')")
        params.append(gender.capitalize())
        
    if usage and usage.lower() != "all":
        conditions.append("usage = ?")
        params.append(usage)
        
    if color and color.lower() != "all":
        conditions.append("color = ?")
        params.append(color.lower())
        
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    
    with get_db() as db:
        # Total count
        count_query = f"SELECT COUNT(*) as count FROM catalog_items {where_clause}"
        cur = db.execute(count_query, params)
        total = cur.fetchone()["count"]
        
        # Paginated items
        items_query = f"SELECT * FROM catalog_items {where_clause} ORDER BY id ASC LIMIT ? OFFSET ?"
        cur = db.execute(items_query, params + [limit, offset])
        rows = cur.fetchall()
        
        items = [CatalogItem(**dict(r)) for r in rows]
        
    return {
        "items": items,
        "total": total,
        "page": page,
        "limit": limit
    }
