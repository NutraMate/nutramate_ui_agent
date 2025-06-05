import Image from "next/image";

type ImageProps = Omit<React.ComponentProps<typeof Image>, "src" | "alt">;

export function Logo(props: ImageProps) {
  return (
    <Image
      src="/logo.webp"
      alt="NutraMate Logo"
      width={800}
      height={200}
      {...props}
    />
  );
}

export function LogoIcon(props: ImageProps) {
  return (
    <Image
      src="/logo-icon.webp"
      alt="NutraMate Logo Icon"
      width={100}
      height={100}
      {...props}
    />
  );
}
