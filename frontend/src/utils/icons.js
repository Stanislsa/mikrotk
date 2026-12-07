import {
  createIcons, Activity, ChevronDown, Construction, Globe, HardDrive,
  LayoutDashboard, List, LogOut, Menu, Network, RefreshCw, Router,
  Server, Settings, Shield, Stethoscope, Sun, User, Users, Wifi, X,
} from 'lucide';

const icons = {
  Activity, ChevronDown, Construction, Globe, HardDrive, LayoutDashboard,
  List, LogOut, Menu, Network, RefreshCw, Router, Server, Settings,
  Shield, Stethoscope, Sun, User, Users, Wifi, X,
};

export function renderIcons() {
  createIcons({ icons, attrs: { 'aria-hidden': 'true', focusable: 'false' } });
}
