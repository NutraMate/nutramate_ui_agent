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
