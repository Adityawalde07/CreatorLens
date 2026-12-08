export function AuthShowcaseIllustration() {
  return (
    <svg
      viewBox="0 0 360 220"
      className="mx-auto w-full max-w-[320px]"
      role="img"
      aria-label="Creator growth metrics illustration"
    >
      <defs>
        <linearGradient id="authBarGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#A78BFA" />
          <stop offset="100%" stopColor="#6D4AFF" stopOpacity="0.35" />
        </linearGradient>
        <linearGradient id="authArrow" x1="0" y1="1" x2="1" y2="0">
          <stop offset="0%" stopColor="#7C3AED" />
          <stop offset="100%" stopColor="#F472B6" />
        </linearGradient>
      </defs>
      <ellipse cx="180" cy="196" rx="130" ry="12" fill="#0F0A28" opacity="0.55" />
      <rect x="64" y="132" width="32" height="56" rx="8" fill="url(#authBarGrad)" />
      <rect x="114" y="108" width="32" height="80" rx="8" fill="url(#authBarGrad)" />
      <rect x="164" y="84" width="32" height="104" rx="8" fill="url(#authBarGrad)" />
      <rect x="214" y="60" width="32" height="128" rx="8" fill="url(#authBarGrad)" />
      <rect x="264" y="40" width="32" height="148" rx="8" fill="url(#authBarGrad)" />
      <path
        d="M52 142 C110 120, 175 90, 290 30"
        fill="none"
        stroke="url(#authArrow)"
        strokeWidth="6"
        strokeLinecap="round"
      />
      <polygon points="296,24 274,25 288,43" fill="#F472B6" />
      <g transform="translate(86, 152)">
        <rect width="46" height="32" rx="9" fill="#EF4444" />
        <polygon points="19,10 19,22 30,16" fill="#FFFFFF" />
      </g>
      <g transform="translate(154, 144)">
        <rect width="42" height="42" rx="12" fill="#EC4899" />
        <rect x="8" y="8" width="26" height="26" rx="7" fill="none" stroke="#FFFFFF" strokeWidth="2.4" />
        <circle cx="21" cy="21" r="6" fill="none" stroke="#FFFFFF" strokeWidth="2.4" />
        <circle cx="29" cy="13" r="1.8" fill="#FFFFFF" />
      </g>
    </svg>
  );
}

export function HeroCreatorIllustration() {
  return (
    <div className="relative mx-auto w-full max-w-[460px] py-4">
      <div className="card-frosted overflow-hidden rounded-card p-5 shadow-popover">
        <div className="flex items-center justify-between border-b border-border/80 pb-3">
          <div className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full bg-danger/70" />
            <span className="h-2.5 w-2.5 rounded-full bg-warning/70" />
            <span className="h-2.5 w-2.5 rounded-full bg-success/70" />
            <span className="ml-2 text-xs font-semibold text-ink-2">CreatorLens Studio</span>
          </div>
          <span className="rounded-badge bg-primary-soft px-2.5 py-0.5 text-[11px] font-semibold text-primary">
            Demo preview
          </span>
        </div>

        <div className="mt-4 grid grid-cols-3 gap-3">
          <div className="rounded-button border border-border bg-bg-soft/80 p-3">
            <p className="text-[11px] text-ink-2">28-Day Views</p>
            <p className="mt-1 font-heading text-lg font-extrabold text-ink">12.5K</p>
          </div>
          <div className="rounded-button border border-border bg-bg-soft/80 p-3">
            <p className="text-[11px] text-ink-2">Health Score</p>
            <p className="mt-1 font-heading text-lg font-extrabold text-success">72 / 100</p>
          </div>
          <div className="rounded-button border border-border bg-bg-soft/80 p-3">
            <p className="text-[11px] text-ink-2">Confidence</p>
            <p className="mt-1 font-heading text-lg font-extrabold text-primary">High</p>
          </div>
        </div>

        <div className="mt-4 rounded-button border border-border bg-surface p-3">
          <svg
            viewBox="0 0 360 130"
            className="w-full"
            role="img"
            aria-label="CreatorLens Studio analytics preview curve"
          >
            <defs>
              <linearGradient id="heroCurveFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#6D4AFF" stopOpacity="0.28" />
                <stop offset="100%" stopColor="#6D4AFF" stopOpacity="0.02" />
              </linearGradient>
            </defs>
            <line x1="16" y1="30" x2="344" y2="30" stroke="#E6E1F5" strokeDasharray="4 4" />
            <line x1="16" y1="68" x2="344" y2="68" stroke="#E6E1F5" strokeDasharray="4 4" />
            <line x1="16" y1="106" x2="344" y2="106" stroke="#E6E1F5" strokeDasharray="4 4" />
            <path
              d="M16 96 C64 92, 92 66, 134 72 C178 78, 212 42, 256 48 C292 52, 316 24, 344 22 L344 114 L16 114 Z"
              fill="url(#heroCurveFill)"
            />
            <path
              d="M16 96 C64 92, 92 66, 134 72 C178 78, 212 42, 256 48 C292 52, 316 24, 344 22"
              fill="none"
              stroke="#6D4AFF"
              strokeWidth="3.5"
              strokeLinecap="round"
            />
            <circle cx="134" cy="72" r="4.5" fill="#6D4AFF" />
            <circle cx="256" cy="48" r="4.5" fill="#6D4AFF" />
            <circle cx="344" cy="22" r="5" fill="#168A5B" stroke="#FFFFFF" strokeWidth="2" />
          </svg>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-ink-2">
          <span>Finding: Hook retention drop at 0:18</span>
          <span className="font-semibold text-primary">Observed trend · Caveat included</span>
        </div>
      </div>
    </div>
  );
}

export function AssistantMascot() {
  return (
    <svg
      viewBox="0 0 220 200"
      className="mx-auto w-full max-w-[200px]"
      role="img"
      aria-label="CreatorLens AI assistant mascot"
    >
      <defs>
        <linearGradient id="botBody" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="100%" stopColor="#E9E2FF" />
        </linearGradient>
      </defs>
      <ellipse cx="110" cy="180" rx="68" ry="10" fill="#6D4AFF" opacity="0.14" />
      {/* Headset */}
      <path
        d="M52 94 C52 44, 168 44, 168 94"
        fill="none"
        stroke="#6D4AFF"
        strokeWidth="9"
        strokeLinecap="round"
      />
      <rect x="38" y="76" width="20" height="36" rx="9" fill="#5936E6" />
      <rect x="162" y="76" width="20" height="36" rx="9" fill="#5936E6" />
      {/* Head */}
      <rect x="56" y="48" width="108" height="84" rx="28" fill="url(#botBody)" stroke="#D8CEFA" strokeWidth="3" />
      <rect x="70" y="66" width="80" height="48" rx="16" fill="#1F1B3A" />
      {/* Glowing eyes & smile */}
      <circle cx="94" cy="88" r="6" fill="#60A5FA" />
      <circle cx="126" cy="88" r="6" fill="#60A5FA" />
      <path d="M98 101 Q110 109 122 101" fill="none" stroke="#60A5FA" strokeWidth="3" strokeLinecap="round" />
      {/* Body & laptop */}
      <rect x="72" y="136" width="76" height="36" rx="16" fill="url(#botBody)" stroke="#D8CEFA" strokeWidth="3" />
      <rect x="64" y="148" width="92" height="30" rx="8" fill="#6D4AFF" />
      <circle cx="110" cy="163" r="4" fill="#FFFFFF" opacity="0.85" />
    </svg>
  );
}
