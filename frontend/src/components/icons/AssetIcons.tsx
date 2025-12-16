import {
  Flame,
  User,
  Truck,
  Volume2,
  FlaskConical,
  DoorOpen,
  Zap,
  HelpCircle,
  Ruler,
  type LucideIcon,
} from 'lucide-react';

// Map icon names from backend to Lucide icons
const iconMap: Record<string, LucideIcon> = {
  'fire-extinguisher': Flame,
  'user': User,
  'forklift': Truck,
  'volume-high': Volume2,
  'flask': FlaskConical,
  'door-open': DoorOpen,
  'bolt': Zap,
  'ruler': Ruler,
};

interface AssetIconProps {
  iconName: string;
  size?: number;
  color?: string;
  className?: string;
}

export function AssetIcon({ iconName, size = 24, color = 'currentColor', className }: AssetIconProps) {
  const Icon = iconMap[iconName] || HelpCircle;
  return <Icon size={size} color={color} className={className} />;
}

export { iconMap };
