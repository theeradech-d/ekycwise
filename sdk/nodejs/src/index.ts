import axios, { AxiosInstance } from 'axios';
import FormData from 'form-data';
import fs from 'fs';
import { EkycWiseClientConfig, GlareResponse, SegmentResponse } from './types';

// --- Client ---

export class EkycWiseClient {
    private client: AxiosInstance;
    private config: EkycWiseClientConfig;

    constructor(config: EkycWiseClientConfig) {
        this.config = config;
        this.client = axios.create({
            baseURL: config.baseUrl,
            auth: {
                username: '-', // Basic Auth User (can be anything based on server logic)
                password: config.apiKey
            }
        });
    }

    /**
     * Detects glare in an image.
     * @param imagePath Path to the image file or Buffer.
     * @param referenceId Unique reference ID for logging.
     */
    async detectGlare(imagePath: string | Buffer, referenceId: string): Promise<GlareResponse> {
        const formData = new FormData();

        if (typeof imagePath === 'string') {
            formData.append('file', fs.createReadStream(imagePath));
        } else {
            formData.append('file', imagePath, { filename: 'upload.jpg' });
        }

        formData.append('reference_id', referenceId);

        const response = await this.client.post<GlareResponse>('/v1/detect-glare', formData, {
            headers: {
                ...formData.getHeaders()
            }
        });

        return response.data;
    }

    /**
     * Segments the central object in an image.
     * @param imagePath Path to the image file or Buffer.
     * @param referenceId Unique reference ID for logging.
     */
    async detectSegment(imagePath: string | Buffer, referenceId: string): Promise<SegmentResponse> {
        const formData = new FormData();

        if (typeof imagePath === 'string') {
            formData.append('file', fs.createReadStream(imagePath));
        } else {
            formData.append('file', imagePath, { filename: 'upload.jpg' });
        }

        formData.append('reference_id', referenceId);

        const response = await this.client.post<SegmentResponse>('/v1/detect-segment', formData, {
            headers: {
                ...formData.getHeaders()
            }
        });

        return response.data;
    }
}
