import * as React from "react";

import { cn } from "@/lib/utils";

export type InputProps = React.InputHTMLAttributes<HTMLInputElement>;

const Input = React.forwardRef<HTMLInputElement, InputProps>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      "field-input h-12 rounded-[3px] border border-borderSoft bg-bgField px-3 font-body text-[17px] font-normal text-accentDeep placeholder:text-muted focus:border-accentPrimary focus:outline-none",
      className
    )}
    {...props}
  />
));

Input.displayName = "Input";

export { Input };
