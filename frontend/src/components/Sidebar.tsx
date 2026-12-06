import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Bell,
  ChevronDown,
  Columns3,
  Compass,
  FileSearch,
  GitBranch,
  GraduationCap,
  Layers,
  LayoutDashboard,
  LifeBuoy,
  ListChecks,
  LogOut,
  Map,
  PanelLeftClose,
  PanelLeftOpen,
  Scale,
  Settings,
  ShieldAlert,
  ShieldCheck,
  UserCircle,
  Users,
  X,
  type LucideIcon,
} from 'lucide-react';
import './Sidebar.css';

export interface SidebarNavLeaf {
  id: string;
  label: string;
  to: string;
  icon: LucideIcon;
  roles?: string[];
}

export interface SidebarNavGroup {
  id: string;
  label: string;
  icon: LucideIcon;
  standalone?: boolean;
  to?: string;
  roles?: string[];
  children?: SidebarNavLeaf[];
}

export const SIDEBAR_NAVIGATION: SidebarNavGroup[] = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    to: '/dashboard',
    icon: LayoutDashboard,
    standalone: true,
  },
  {
    id: 'student-management',
    label: 'Student Management',
    icon: UserCircle,
    children: [
      { id: 'student-profile', label: 'Student Profile', to: '/profile', icon: UserCircle, roles: ['STUDENT', 'TEAM_MEMBER', 'ADMIN'] },
      { id: 'team-workspace', label: 'Team Workspace', to: '/team', icon: Users, roles: ['STUDENT', 'TEAM_MEMBER', 'ADMIN'] },
      { id: 'faculty-mentor', label: 'Faculty / Mentor', to: '/faculty', icon: GraduationCap, roles: ['FACULTY', 'MENTOR', 'ADMIN', 'STUDENT'] },
    ],
  },
  {
    id: 'project-planning',
    label: 'Project Planning',
    icon: Compass,
    children: [
      { id: 'project-discovery', label: 'Project Discovery', to: '/discovery', icon: Compass, roles: ['STUDENT', 'ADMIN'] },
      { id: 'compare-projects', label: 'Compare Projects', to: '/comparison', icon: Scale, roles: ['STUDENT', 'ADMIN'] },
      { id: 'evidence-research', label: 'Evidence & Research', to: '/evidence', icon: FileSearch },
      { id: 'architecture', label: 'Architecture', to: '/architecture', icon: Layers },
      { id: 'mvp-scope', label: 'MVP Scope', to: '/mvp', icon: ListChecks, roles: ['STUDENT', 'TEAM_MEMBER', 'ADMIN'] },
      { id: 'roadmap-adaptive', label: 'Roadmap & Adaptive', to: '/roadmap', icon: Map },
    ],
  },
  {
    id: 'project-execution',
    label: 'Project Execution',
    icon: Columns3,
    children: [
      { id: 'mentor-lab', label: 'Mentor Lab', to: '/mentor-lab', icon: LifeBuoy },
      { id: 'kanban-board', label: 'Kanban Board', to: '/kanban', icon: Columns3 },
      { id: 'github-activity', label: 'GitHub Activity', to: '/github', icon: GitBranch },
    ],
  },
  {
    id: 'quality-security',
    label: 'Quality & Security',
    icon: ShieldAlert,
    children: [
      { id: 'cybersecurity', label: 'Cybersecurity', to: '/security', icon: ShieldAlert },
      { id: 'risk-analytics', label: 'Risk Analytics', to: '/risks', icon: Activity },
    ],
  },
  {
    id: 'system',
    label: 'System',
    icon: Settings,
    children: [
      { id: 'admin-console', label: 'Admin Console', to: '/admin', icon: ShieldCheck, roles: ['ADMIN'] },
      { id: 'notifications', label: 'Notifications', to: '/notifications', icon: Bell },
      { id: 'settings', label: 'Settings', to: '/settings', icon: Settings },
    ],
  },
];

interface SidebarProps {
  activePath: string;
  userRole?: string;
  userName?: string;
  unreadNotifications?: number;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
  onNavigate: (to: string) => void;
  onLogout?: () => void;
}

export default function Sidebar({
  activePath,
  userRole,
  userName,
  unreadNotifications = 0,
  mobileOpen = false,
  onCloseMobile,
  onNavigate,
  onLogout,
}: SidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    'student-management': false,
    'project-planning': false,
    'project-execution': false,
    'quality-security': false,
    system: false,
  });

  const isRouteActive = (to: string) =>
    activePath === to || (to !== '/dashboard' && activePath.startsWith(`${to}/`));

  // Automatically expand the group containing the currently active route
  useEffect(() => {
    const activeGroup = SIDEBAR_NAVIGATION.find((sec) =>
      sec.children?.some((child) => isRouteActive(child.to)),
    );
    if (activeGroup) {
      setExpanded((prev) => ({ ...prev, [activeGroup.id]: true }));
    }
  }, [activePath]);

  const toggleGroup = (id: string) => {
    if (collapsed) {
      setCollapsed(false);
      setExpanded((prev) => ({ ...prev, [id]: true }));
      return;
    }
    setExpanded((prev) => ({
      ...prev,
      [id]: !prev[id],
    }));
  };

  const handleNavigate = (to: string) => {
    onNavigate(to);
    onCloseMobile?.();
  };

  const isAllowed = (roles?: string[]) => !roles || (userRole ? roles.includes(userRole) : true);

  return (
    <>
      {mobileOpen && (
        <div
          className="cx-sidebar-backdrop"
          onClick={() => onCloseMobile?.()}
          aria-hidden="true"
        />
      )}

      <aside
        className={`cx-sidebar ${collapsed ? 'collapsed' : ''} ${mobileOpen ? 'mobile-open' : ''}`}
        aria-label="Primary sidebar navigation"
      >
        <div className="cx-brand">
          <Link to="/dashboard" className="cx-brand-link" onClick={() => onCloseMobile?.()}>
            <div className="cx-logo">CX</div>
            {!collapsed && (
              <div className="cx-brand-name">
                CAPSTONEX<span> AI</span>
              </div>
            )}
          </Link>

          <button
            type="button"
            className="cx-collapse"
            onClick={() => setCollapsed((prev) => !prev)}
            title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {collapsed ? <PanelLeftOpen size={19} /> : <PanelLeftClose size={19} />}
          </button>

          <button
            type="button"
            className="cx-mobile-close"
            onClick={() => onCloseMobile?.()}
            aria-label="Close navigation menu"
          >
            <X size={19} />
          </button>
        </div>

        <nav className="cx-navigation">
          {SIDEBAR_NAVIGATION.map((section) => {
            if (!isAllowed(section.roles)) return null;
            const Icon = section.icon;

            if (section.standalone && section.to) {
              const isActive = isRouteActive(section.to);
              return (
                <button
                  key={section.id}
                  type="button"
                  className={`cx-nav-item ${isActive ? 'active' : ''}`}
                  title={collapsed ? section.label : undefined}
                  onClick={() => handleNavigate(section.to!)}
                >
                  <Icon size={19} />
                  {!collapsed && <span>{section.label}</span>}
                </button>
              );
            }

            const visibleChildren = (section.children || []).filter((child) => isAllowed(child.roles));
            if (visibleChildren.length === 0) return null;

            const groupActive = visibleChildren.some((child) => isRouteActive(child.to));

            return (
              <div
                key={section.id}
                className={`cx-nav-group ${groupActive ? 'group-active' : ''}`}
              >
                <button
                  type="button"
                  className={`cx-nav-item cx-group-button ${groupActive ? 'active-parent' : ''}`}
                  title={collapsed ? section.label : undefined}
                  onClick={() => toggleGroup(section.id)}
                  aria-expanded={!!expanded[section.id]}
                >
                  <Icon size={19} />
                  {!collapsed && (
                    <>
                      <span>{section.label}</span>
                      <ChevronDown
                        className={`cx-chevron ${expanded[section.id] ? 'rotated' : ''}`}
                        size={16}
                      />
                    </>
                  )}
                </button>

                {!collapsed && (
                  <div className={`cx-submenu ${expanded[section.id] ? 'open' : ''}`}>
                    <div className="cx-submenu-inner">
                      {visibleChildren.map((item) => {
                        const ChildIcon = item.icon;
                        const childActive = isRouteActive(item.to);
                        return (
                          <button
                            key={item.id}
                            type="button"
                            className={`cx-sub-item ${childActive ? 'active' : ''}`}
                            onClick={() => handleNavigate(item.to)}
                          >
                            <ChildIcon size={17} />
                            <span>{item.label}</span>
                            {item.id === 'notifications' && unreadNotifications > 0 && (
                              <span className="cx-badge">{unreadNotifications}</span>
                            )}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </nav>

        {(userName || onLogout) && (
          <div className="cx-sidebar-user">
            {!collapsed && userName && (
              <div className="cx-user-meta">
                <span className="cx-user-name">{userName}</span>
                {userRole && <span className="cx-user-role">{userRole}</span>}
              </div>
            )}
            {onLogout && (
              <button
                type="button"
                className="cx-logout-btn"
                onClick={onLogout}
                title={collapsed ? 'Sign Out' : undefined}
              >
                <LogOut size={15} />
                {!collapsed && <span>Sign Out</span>}
              </button>
            )}
          </div>
        )}

        <div className="cx-sidebar-footer" title={collapsed ? 'Capstonex AI Workspace' : undefined}>
          <span className="cx-status-dot" />
          {!collapsed && <span>Capstonex AI Workspace</span>}
        </div>
      </aside>
    </>
  );
}
