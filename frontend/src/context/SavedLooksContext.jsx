import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { useToast } from './ToastContext';

const SavedLooksContext = createContext(null);
const STORAGE_KEY = 'fitsense_saved_looks_v1';

export const SavedLooksProvider = ({ children }) => {
  const [savedLooks, setSavedLooks] = useState([]);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);
  const { addToast } = useToast();

  useEffect(() => {
    try {
      const data = localStorage.getItem(STORAGE_KEY);
      if (data) {
        setSavedLooks(JSON.parse(data));
      }
    } catch (e) {
      console.error('Failed to load saved looks from localStorage', e);
    }
  }, []);

  const persist = useCallback((looks) => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(looks));
    } catch (e) {
      console.error('Failed to save looks', e);
    }
  }, []);

  const toggleSaveLook = useCallback(
    (outfit) => {
      setSavedLooks((prev) => {
        const exists = prev.some((look) => look.id === outfit.id);
        const updated = exists
          ? prev.filter((look) => look.id !== outfit.id)
          : [{ ...outfit, savedAt: new Date().toISOString() }, ...prev];
        persist(updated);
        addToast(
          exists
            ? `Removed "${outfit.name}" from saved looks.`
            : `Saved "${outfit.name}" to your looks.`,
          exists ? 'info' : 'success'
        );
        return updated;
      });
    },
    [addToast, persist]
  );

  const removeLookWithUndo = useCallback(
    (outfit) => {
      let removedIndex = -1;
      setSavedLooks((prev) => {
        removedIndex = prev.findIndex((l) => l.id === outfit.id);
        const updated = prev.filter((l) => l.id !== outfit.id);
        persist(updated);
        return updated;
      });

      addToast(`Removed "${outfit.name}".`, 'info', 5000, {
        label: 'Undo',
        onClick: () => {
          setSavedLooks((prev) => {
            if (prev.some((l) => l.id === outfit.id)) return prev;
            const restored = [...prev];
            const insertAt = removedIndex >= 0 ? Math.min(removedIndex, restored.length) : 0;
            restored.splice(insertAt, 0, outfit);
            persist(restored);
            return restored;
          });
        },
      });
    },
    [addToast, persist]
  );

  const removeLook = useCallback(
    (outfitId) => {
      setSavedLooks((prev) => {
        const target = prev.find((l) => l.id === outfitId);
        const updated = prev.filter((l) => l.id !== outfitId);
        persist(updated);
        if (target) {
          addToast(`Removed "${target.name}" from saved looks.`, 'info');
        }
        return updated;
      });
    },
    [addToast, persist]
  );

  const isSaved = useCallback(
    (outfitId) => savedLooks.some((look) => look.id === outfitId),
    [savedLooks]
  );

  return (
    <SavedLooksContext.Provider
      value={{
        savedLooks,
        toggleSaveLook,
        removeLook,
        removeLookWithUndo,
        isSaved,
        isDrawerOpen,
        setIsDrawerOpen,
      }}
    >
      {children}
    </SavedLooksContext.Provider>
  );
};

// eslint-disable-next-line react-refresh/only-export-components
export const useSavedLooks = () => {
  const context = useContext(SavedLooksContext);
  if (!context) {
    throw new Error('useSavedLooks must be used within a SavedLooksProvider');
  }
  return context;
};
