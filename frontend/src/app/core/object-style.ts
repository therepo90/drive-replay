import { ObjectKind } from '../gen/drive_pb';

export interface ObjectStyle {
  label: string;
  color: string;
}

/** The same colour marks a kind of road user on the videos and in the 3D view. */
export const OBJECT_STYLES: Record<ObjectKind, ObjectStyle> = {
  [ObjectKind.UNSPECIFIED]: { label: 'Object', color: '#9aa7b4' },
  [ObjectKind.CAR]: { label: 'Car', color: '#3dd6c3' },
  [ObjectKind.TRUCK]: { label: 'Truck', color: '#ffb43d' },
  [ObjectKind.PEDESTRIAN]: { label: 'Pedestrian', color: '#ff5f7e' },
  [ObjectKind.CYCLIST]: { label: 'Cyclist', color: '#b78bff' },
};
