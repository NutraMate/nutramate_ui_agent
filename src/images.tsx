import Image from "next/image";

interface ImageProps {
  className?: string;
}

export function Logo({ className }: ImageProps) {
  return (
    <Image
      src="/logo.webp"
      alt="NutraMate Logo"
      width={800}
      height={200}
      className={className}
    />
  );
}

export function LogoIcon({ className }: ImageProps) {
  return (
    <Image
      src="/logo-icon.webp"
      alt="NutraMate Logo Icon"
      width={100}
      height={100}
      className={className}
    />
  );
}
