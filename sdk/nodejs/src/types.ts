
export interface EkycWiseClientConfig {
    baseUrl: string;
    apiKey: string;
    adminApiKey?: string;
}

export interface ImageDimensions {
    w: number;
    h: number;
}

export interface Box {
    x: number;
    y: number;
    w: number;
    h: number;
}

export interface GlareResponse {
    reference_id: string;
    image: ImageDimensions;
    glare: number;
    results: Box[];
}

export interface SegmentResponse {
    reference_id: string;
    image: ImageDimensions;
    positive_zone: number;
    negative_zone: number;
    positive_box: Box;
    negative_box: Box;
}
