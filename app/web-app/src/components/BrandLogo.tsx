import { cn } from "@/lib/utils";

interface BrandLogoProps {
  className?: string;
  imageClassName?: string;
  showText?: boolean;
}

export function BrandLogo({ className, imageClassName, showText = true }: BrandLogoProps) {
  return (
    <div className={cn("flex items-center gap-3 min-w-0", className)}>
      <img
        src="/logo.png"
        alt="Bubblebytez logo"
        className={cn("h-10 w-10 rounded-xl object-contain shrink-0", imageClassName)}
      />
      {showText && (
        <span className="text-lg font-semibold text-foreground truncate">
          Bubblebytez
        </span>
      )}
    </div>
  );
}
