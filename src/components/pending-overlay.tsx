import { Loader2 } from "lucide-react";
import logo from "@/assets/logo.webp";
import { createContext, useContext, useReducer } from "react";

type State = {
  showPendingOverlay: boolean;
  pendingOverlayMessage: string | null;
};

type Action =
  | { type: "SET_SHOW_PENDING_OVERLAY"; value: boolean }
  | { type: "SET_PENDING_OVERLAY_MESSAGE"; value: string | null };

const PendingOverlayContext = createContext<{
  state: State;
  dispatch: React.Dispatch<Action>;
} | null>(null);

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case "SET_SHOW_PENDING_OVERLAY":
      return {
        ...state,
        showPendingOverlay: action.value,
        pendingOverlayMessage: action.value
          ? state.pendingOverlayMessage
          : null,
      };
    case "SET_PENDING_OVERLAY_MESSAGE":
      return {
        ...state,
        pendingOverlayMessage: action.value,
      };
    default:
      return state;
  }
}

export function usePendingOverlay() {
  const context = useContext(PendingOverlayContext);
  if (context === null) {
    throw new Error(
      "usePendingOverlay must be used inside PendingOverlayProvider",
    );
  }
  return context;
}

export function PendingOverlayProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  const [state, dispatch] = useReducer(reducer, {
    showPendingOverlay: false,
    pendingOverlayMessage: null,
  });

  return (
    <PendingOverlayContext.Provider
      value={{
        state,
        dispatch,
      }}
    >
      {children}
    </PendingOverlayContext.Provider>
  );
}

export default function PendingOverlay() {
  const { state } = usePendingOverlay();

  if (!state.showPendingOverlay) {
    return null;
  }

  return (
    <div className="absolute inset-0 z-60 h-screen w-screen bg-background">
      <div className="-translate-1/2 relative top-1/2 left-1/2">
        <div className="flex flex-col items-center justify-center gap-2">
          <img src={logo} alt="NutraMate Logo" className="w-sm" />
          <Loader2 className="size-9 animate-spin" />
          {state.pendingOverlayMessage && (
            <p className="text-muted-foreground">
              {state.pendingOverlayMessage}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
