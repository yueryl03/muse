import type { Metadata } from "next";
import { LayerEditor } from "@/components/studio/layer-editor";

export const metadata: Metadata = { title: "Layer editor" };

export default async function LayerPage({
  params,
}: PageProps<"/studio/library/[id]">) {
  const { id } = await params;
  return <LayerEditor key={id} assetId={id} />;
}
