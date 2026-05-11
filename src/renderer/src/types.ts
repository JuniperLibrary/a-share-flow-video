export interface SectorData {
  name: string;
  net: number;
  color: string;
}

export interface BloombergVideoProps {
  dateStr: string;
  displayDate: string;
  totalFrames?: number;
  sectorType: string;
  typeLabel: string;
  sectors: SectorData[];
}
