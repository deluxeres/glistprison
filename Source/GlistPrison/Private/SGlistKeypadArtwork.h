#pragma once
#include "Widgets/SLeafWidget.h"
#include "Framework/Application/SlateApplication.h"
#include "Rendering/SlateRenderer.h"
#include "Rendering/DrawElements.h"
/** Render the supplied mockup only inside the panel's bevelled outline. */
class SGlistKeypadArtwork : public SLeafWidget
{
public:
 SLATE_BEGIN_ARGS(SGlistKeypadArtwork){} SLATE_END_ARGS()
 void Construct(const FArguments&,const FSlateBrush* InBrush){Brush=InBrush;SetVisibility(EVisibility::HitTestInvisible);}
 virtual FVector2D ComputeDesiredSize(float) const override{return FVector2D(500,454);}
 virtual int32 OnPaint(const FPaintArgs&,const FGeometry& G,const FSlateRect&,FSlateWindowElementList& Draw,int32 Layer,const FWidgetStyle& Style,bool) const override
 {
  if(!Brush||!Brush->GetResourceObject())return Layer;
  const FVector2f P[]={{20,0},{480,0},{500,18},{500,434},{480,454},{20,454},{0,434},{0,20}};
  TArray<FSlateVertex> Vertices;TArray<SlateIndex> Indices;
  const FColor Color=Style.GetColorAndOpacityTint().ToFColor(true);
  for(const FVector2f V:P)Vertices.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(G.GetAccumulatedRenderTransform(),V,FVector2f((V.X+23)/575.f,(V.Y+15)/501.f),Color));
  for(int32 I=1;I<7;++I){Indices.Add(0);Indices.Add(I);Indices.Add(I+1);}
  FSlateDrawElement::MakeCustomVerts(Draw,Layer,FSlateApplication::Get().GetRenderer()->GetResourceHandle(*Brush),Vertices,Indices,nullptr,0,0);
  return Layer;
 }
private:const FSlateBrush* Brush=nullptr;
};
