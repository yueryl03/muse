"use client";

import type { ComponentProps } from "react";
import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { cn } from "cn";

const control =
  "h-10 w-full rounded-sm border-line bg-elevated px-3 text-sm shadow-none";

export function TextField({
  label,
  className,
  id,
  ...props
}: ComponentProps<typeof Input> & { label: string }) {
  const fieldId = id ?? props.name;
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={fieldId}>{label}</Label>
      <Input id={fieldId} className={cn(control, "h-10!", className)} {...props} />
    </div>
  );
}

export function AreaField({
  label,
  className,
  id,
  ...props
}: ComponentProps<typeof Textarea> & { label: string }) {
  const fieldId = id ?? props.name;
  return (
    <div className="flex flex-col gap-2">
      <Label htmlFor={fieldId}>{label}</Label>
      <Textarea
        id={fieldId}
        className={cn(
          "min-h-28 rounded-sm border-line bg-elevated px-3 py-2 text-sm shadow-none",
          className,
        )}
        {...props}
      />
    </div>
  );
}

export function ChoiceField({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <div className="flex flex-col gap-2">
      <Label>{label}</Label>
      <Select
        value={value}
        onValueChange={(next) => {
          if (next) onChange(next);
        }}
      >
        <SelectTrigger className={cn(control, "h-10!")}>
          <SelectValue>
            {options.find((option) => option.value === value)?.label}
          </SelectValue>
        </SelectTrigger>
        <SelectContent>
          {options.map((option) => (
            <SelectItem key={option.value} value={option.value}>
              {option.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}
