import {
  Activity,
  BarChart3,
  BrainCircuit,
  Database,
  GitBranch,
  HeartPulse,
  LayoutDashboard,
  PanelLeftClose,
  PanelLeftOpen,
  Sparkles,
  Workflow,
  X,
} from 'lucide-react';

export type NavSectionId =
  | 'overview'
  | 'architecture'
  | 'data-intelligence'
  | 'engineering'
  | 'ai-center'
  | 'analytics'
  | 'health';

export interface NavItem {
  id: NavSectionId;
  label: string;
  group: 'Command' | 'Data & Engineering' | 'Intelligence';
  badge?: string;
  icon: typeof LayoutDashboard;
}

export const NAV_ITEMS: NavItem[] = [
  { id: 'overview', label: 'Executive Overview', group: 'Command', icon: LayoutDashboard },
  { id: 'architecture', label: 'Architecture Flow', group: 'Command', badge: 'Live', icon: GitBranch },
  { id: 'data-intelligence', label: 'Data Intelligence', group: 'Data & Engineering', icon: Database },
  { id: 'engineering', label: 'Engineering Workspace', group: 'Data & Engineering', icon: Workflow },
  { id: 'ai-center', label: 'AI Intelligence Center', group: 'Intelligence', badge: 'Copilot', icon: BrainCircuit },
  { id: 'analytics', label: 'Analytics Studio', group: 'Intelligence', icon: BarChart3 },
  { id: 'health', label: 'System Health', group: 'Intelligence', icon: HeartPulse },
];

const NAV_GROUPS: Array<NavItem['group']> = ['Command', 'Data & Engineering', 'Intelligence'];

interface SidebarProps {
  activeSection: NavSectionId;
  onSelect: (id: NavSectionId) => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
  onGoHome: () => void;
  brandName: string;
}

export function Sidebar({
  activeSection,
  onSelect,
  collapsed,
  onToggleCollapse,
  mobileOpen,
  onCloseMobile,
  onGoHome,
  brandName,
}: SidebarProps) {
  const navContent = (
    <div className="flex h-full flex-col justify-between p-3.5">
      <div>
        {/* Brand Header */}
        <div className="flex items-center justify-between px-1.5 py-2 mb-5">
          <button
            type="button"
            onClick={onGoHome}
            className="flex items-center gap-2.5 text-left group"
            title="Return to Platform Landing"
          >
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-indigo-600 to-cyan-500 text-white shadow-glowBlue">
              <Sparkles className="h-4.5 w-4.5" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <span className="font-display text-base font-bold tracking-tight text-slate-900 block leading-none">
                  {brandName}
                </span>
                <span className="text-[10px] font-mono font-semibold uppercase tracking-widest text-blue-600">
                  Intelligence OS
                </span>
              </div>
            )}
          </button>

          <button
            type="button"
            onClick={onToggleCollapse}
            className="hidden lg:inline-flex p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? (
              <PanelLeftOpen className="h-4 w-4" />
            ) : (
              <PanelLeftClose className="h-4 w-4" />
            )}
          </button>

          <button
            type="button"
            onClick={onCloseMobile}
            className="lg:hidden p-1.5 rounded-lg text-slate-500 hover:text-slate-900 hover:bg-slate-100"
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Grouped Navigation Links */}
        <nav className="space-y-4">
          {NAV_GROUPS.map((groupName) => {
            const items = NAV_ITEMS.filter((item) => item.group === groupName);
            return (
              <div key={groupName} className="space-y-1">
                {!collapsed && (
                  <p className="px-2.5 text-[10px] font-mono font-semibold uppercase tracking-wider text-slate-400">
                    {groupName}
                  </p>
                )}
                {items.map((item) => {
                  const Icon = item.icon;
                  const active = activeSection === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => {
                        onSelect(item.id);
                        onCloseMobile();
                      }}
                      className={`relative w-full flex items-center justify-between gap-2 rounded-xl px-2.5 py-2.5 text-[13px] font-medium transition-all ${
                        active
                          ? 'bg-gradient-to-r from-blue-50 via-indigo-50/70 to-cyan-50/60 text-blue-700 border border-blue-200/90 shadow-sm font-semibold'
                          : 'text-slate-600 hover:bg-slate-100/80 hover:text-slate-900 border border-transparent'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <span
                          className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg transition-colors ${
                            active
                              ? 'bg-blue-600 text-white shadow-sm'
                              : 'bg-slate-100 text-slate-500'
                          }`}
                        >
                          <Icon className="h-3.5 w-3.5" />
                        </span>
                        {!collapsed && <span className="whitespace-nowrap">{item.label}</span>}
                      </div>
                      {!collapsed && item.badge && (
                        <span
                          className={`rounded-md px-1.5 py-0.5 text-[10px] font-mono font-semibold border ${
                            active
                              ? 'bg-white text-blue-700 border-blue-200'
                              : 'bg-blue-50 text-blue-700 border-blue-200/80'
                          }`}
                        >
                          {item.badge}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            );
          })}
        </nav>
      </div>

      {/* Bottom Foundation Status */}
      {!collapsed && (
        <div className="rounded-xl border border-blue-100 bg-gradient-to-br from-blue-50/80 via-indigo-50/60 to-cyan-50/60 p-3.5">
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-800">
            <span className="flex h-2 w-2 rounded-full bg-emerald-500" />
            <Activity className="h-3.5 w-3.5 text-blue-600" />
            <span>Foundation Ready</span>
          </div>
          <p className="text-[11px] text-slate-600 mt-1 leading-relaxed">
            Modular Bronze/Silver/Gold + AI engine ready for problem statement adaptation.
          </p>
        </div>
      )}
    </div>
  );

  return (
    <>
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:block shrink-0 border-r border-slate-200/90 bg-white transition-all duration-200 ${
          collapsed ? 'w-[76px]' : 'w-[284px]'
        }`}
      >
        {navContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div
            className="fixed inset-0 bg-slate-900/25 backdrop-blur-sm"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 w-[272px] bg-white border-r border-slate-200 h-full shadow-elevated">
            {navContent}
          </aside>
        </div>
      )}
    </>
  );
}
