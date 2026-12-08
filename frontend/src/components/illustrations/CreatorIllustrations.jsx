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
    <div className="relative mx-auto w-full max-w-[440px]">
      <svg
        viewBox="0 0 420 320"
        className="w-full"
        role="img"
        aria-label="Creator reviewing channel analytics on a laptop"
      >
        <defs>
          <linearGradient id="heroAura" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#DDD6FE" stopOpacity="0.9" />
            <stop offset="100%" stopColor="#EDE9FE" stopOpacity="0.4" />
          </linearGradient>
          <linearGradient id="hoodieGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#7C5CFF" />
            <stop offset="100%" stopColor="#5936E6" />
          </linearGradient>
        </defs>
        <circle cx="215" cy="168" r="132" fill="url(#heroAura)" />
        {/* Background analytics bars */}
        <rect x="275" y="182" width="22" height="72" rx="6" fill="#C4B5FD" />
        <rect x="307" y="148" width="22" height="106" rx="6" fill="#A78BFA" />
        <rect x="339" y="114" width="22" height="140" rx="6" fill="#6D4AFF" />
        <path
          d="M270 165 L350 96"
          stroke="#6D4AFF"
          strokeWidth="4"
          strokeLinecap="round"
        />
        <polygon points="356,91 340,94 351,106" fill="#6D4AFF" />

        {/* Stylized creator character */}
        <ellipse cx="185" cy="262" rx="74" ry="18" fill="#1F1B3A" opacity="0.16" />
        <path d="M122 254 C126 196, 244 196, 248 254 Z" fill="url(#hoodieGrad)" />
        <circle cx="185" cy="148" r="36" fill="#FCD5B5" />
        <path
          d="M148 144 C148 112, 224 106, 222 146 C210 128, 166 126, 148 144 Z"
          fill="#2D235C"
        />
        <circle cx="174" cy="148" r="3" fill="#1F1B3A" />
        <circle cx="196" cy="148" r="3" fill="#1F1B3A" />
        <path d="M176 161 Q185 168 194 161" fill="none" stroke="#9A5B47" strokeWidth="2.5" strokeLinecap="round" />

        {/* Laptop */}
        <rect x="132" y="200" width="106" height="62" rx="10" fill="#2A244A" />
        <rect x="139" y="207" width="92" height="48" rx="6" fill="#F6F3FF" />
        <circle cx="185" cy="231" r="8" fill="#6D4AFF" opacity="0.25" />
        <rect x="116" y="258" width="138" height="10" rx="5" fill="#4338CA" />
      </svg>

      <div className="card-frosted absolute right-2 top-4 rounded-card px-3.5 py-2.5 text-xs">
        <p className="font-semibold text-ink">28-Day Views</p>
        <p className="font-heading text-base font-bold text-primary">Observed trend · Demo</p>
      </div>
      <div className="card-frosted absolute left-0 bottom-8 rounded-card px-3.5 py-2.5 text-xs">
        <p className="font-semibold text-ink">4-Pillar Health</p>
        <p className="font-heading text-base font-bold text-success">Evidence-backed</p>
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
