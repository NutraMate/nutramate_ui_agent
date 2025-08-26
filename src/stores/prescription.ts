import { create } from "zustand";

interface PrescriptionStore {
  workName: string | null;
  prescriptionName: string | null;

  setWorkName: (workName: string) => void;
  setPrescriptionName: (prescriptionName: string) => void;
  clear: () => void;
}

export const usePrescriptionStore = create<PrescriptionStore>((set) => ({
  workName: null,
  prescriptionName: null,

  setWorkName(workName: string) {
    set({ workName });
  },

  setPrescriptionName(prescriptionName: string) {
    set({ prescriptionName });
  },

  clear() {
    set({ workName: null, prescriptionName: null });
  },
}));
