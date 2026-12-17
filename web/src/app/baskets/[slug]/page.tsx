import BasketDetailClient from "@/components/three-baskets/BasketDetailClient";

export function generateStaticParams() {
  return [
    { slug: "equity-core" },
    { slug: "multi-asset-balanced" },
    { slug: "mf-wealth-core" },
    { slug: "mf-wealth-core-direct" },
    { slug: "mf-aggressive-direct" },
    { slug: "mf-balanced-direct" },
    { slug: "mf-conservative-direct" },
  ];
}

export default async function BasketDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  return <BasketDetailClient slug={slug} />;
}
