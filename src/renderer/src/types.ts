export interface SectorData {
  name: string;
  net: number;
  color: string;
}

export interface BloombergVideoProps {
  dateStr: string;
  displayDate: string;
  totalFrames?: number;
  sectors: SectorData[];
}
